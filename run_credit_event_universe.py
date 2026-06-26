"""
run_credit_event_universe.py — W1.3 pre-registered credit-event universe test.

For each pre-registered ticker (modules/universe_builder.py):
  1. fetch daily prices (data_loader.load; yfinance 1990-2023 if uncached)
  2. fetch SEC EDGAR 8-Ks (news_loader.fetch_edgar)
  3. run module_01a keyword EDGAR through BacktestEngine(100k,0.001,0.0005,warmup=30)
  4. run buy&hold through the SAME engine config
  5. compare max_drawdown(01a) vs max_drawdown(buyhold)

Aggregate: fraction of tickers where 01a reduced max drawdown, mean/median
reduction. Output -> results/credit_event_universe.json

Skip a ticker only if BOTH price and EDGAR fail. Report every failure verbatim.
"""

import json
import traceback
from pathlib import Path

import pandas as pd

from modules.universe_builder import all_tickers, sector_of
from modules.data_loader import load
from modules.news_loader import fetch_edgar, _load_cache
from modules.backtest_engine import BacktestEngine
from modules.strategies.long_term.module_01a_edgar_algo import make_strategy

CAP = 100_000
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 30


def buyhold_strategy(data: pd.DataFrame):
    """Buy at first bar, hold. Same position sizing convention as module_01a."""
    full_position = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: full_position


def run_one(ticker: str) -> dict:
    """Return a per-ticker result dict, or {'status':'failed', ...}."""
    rec = {"ticker": ticker, "sector": sector_of(ticker)}

    # --- prices ---
    price_ok = False
    try:
        data = load(ticker)
        if data.empty or len(data) < WARMUP + 5:
            raise ValueError(f"insufficient price rows ({len(data)})")
        rec["price_rows"] = int(len(data))
        rec["price_start"] = str(data.index.min().date())
        rec["price_end"] = str(data.index.max().date())
        price_ok = True
    except Exception as e:
        rec["price_error"] = f"{e.__class__.__name__}: {e}"

    # --- EDGAR 8-Ks ---
    edgar_ok = False
    try:
        filings = fetch_edgar(ticker)
        rec["edgar_filings"] = int(len(filings))
        edgar_ok = len(filings) > 0
        if not edgar_ok:
            rec["edgar_error"] = "0 8-K filings returned"
    except Exception as e:
        rec["edgar_error"] = f"{e.__class__.__name__}: {e}"

    if not price_ok and not edgar_ok:
        rec["status"] = "failed"
        return rec
    if not price_ok:
        rec["status"] = "failed"  # cannot backtest without prices
        return rec
    if not edgar_ok:
        # No EDGAR -> module_01a degenerates to buy&hold (composite always 0).
        # That is not a meaningful test of the strategy, so mark failed.
        rec["status"] = "failed"
        return rec

    # --- backtests (same engine config for both) ---
    try:
        strat_01a = make_strategy(ticker, data, initial_capital=CAP)
        eng_01a = BacktestEngine(initial_capital=CAP, commission=COMMISSION, slippage=SLIPPAGE)
        eng_01a.run(data, strat_01a, warmup_periods=WARMUP)
        m_01a = eng_01a.calculate_metrics()

        eng_bh = BacktestEngine(initial_capital=CAP, commission=COMMISSION, slippage=SLIPPAGE)
        eng_bh.run(data, buyhold_strategy(data), warmup_periods=WARMUP)
        m_bh = eng_bh.calculate_metrics()

        # DD reduction in percentage points: how much LESS deep is 01a's drawdown.
        # max_drawdown is negative; "less negative" = improvement. pp > 0 means 01a helped.
        dd_01a = m_01a["max_drawdown"]
        dd_bh = m_bh["max_drawdown"]
        dd_reduction_pp = round((abs(dd_bh) - abs(dd_01a)) * 100, 2)

        rec["status"] = "ok"
        rec["module_01a"] = m_01a
        rec["buyhold"] = m_bh
        rec["maxDD_01a"] = dd_01a
        rec["maxDD_buyhold"] = dd_bh
        rec["dd_reduction_pp"] = dd_reduction_pp
        rec["dd_reduced"] = bool(dd_reduction_pp > 0)
    except Exception as e:
        rec["status"] = "failed"
        rec["backtest_error"] = f"{e.__class__.__name__}: {e}\n{traceback.format_exc()}"

    return rec


def main():
    tickers = all_tickers()
    print(f"=== Pre-registered credit-event universe: {len(tickers)} tickers ===\n")

    results = []
    for i, t in enumerate(tickers, 1):
        print(f"\n[{i}/{len(tickers)}] {t} ({sector_of(t)})")
        try:
            rec = run_one(t)
        except Exception as e:
            rec = {"ticker": t, "sector": sector_of(t), "status": "failed",
                   "fatal_error": f"{e.__class__.__name__}: {e}"}
        results.append(rec)
        if rec["status"] == "ok":
            print(f"    OK  01a maxDD={rec['maxDD_01a']:>7.1%}  "
                  f"B&H maxDD={rec['maxDD_buyhold']:>7.1%}  "
                  f"reduction={rec['dd_reduction_pp']:>6.2f}pp  "
                  f"reduced={rec['dd_reduced']}")
        else:
            errs = {k: v for k, v in rec.items()
                    if k.endswith("_error") or k == "fatal_error"}
            print(f"    FAILED — {errs}")

    ok = [r for r in results if r["status"] == "ok"]
    failed = [r for r in results if r["status"] != "ok"]

    aggregate = {
        "n_total": len(tickers),
        "n_ok": len(ok),
        "n_failed": len(failed),
        "failed_tickers": [r["ticker"] for r in failed],
    }
    if ok:
        reductions = [r["dd_reduction_pp"] for r in ok]
        reduced = [r for r in ok if r["dd_reduced"]]
        reductions_sorted = sorted(reductions)
        n = len(reductions_sorted)
        median = (reductions_sorted[n // 2] if n % 2
                  else (reductions_sorted[n // 2 - 1] + reductions_sorted[n // 2]) / 2)
        aggregate.update({
            "n_dd_reduced": len(reduced),
            "frac_dd_reduced": round(len(reduced) / len(ok), 4),
            "mean_dd_reduction_pp": round(sum(reductions) / len(reductions), 2),
            "median_dd_reduction_pp": round(median, 2),
            "min_dd_reduction_pp": min(reductions),
            "max_dd_reduction_pp": max(reductions),
        })

    out = {
        "preregistered_criteria": (
            "Large-cap US names selected EX-ANTE by sector membership in "
            "credit-event-prone sectors (financials, industrials, energy, "
            "transportation, retail/consumer-cyclical). List fixed before any "
            "backtest. Selection by SECTOR, not by knowing which names had distress."
        ),
        "engine": {"initial_capital": CAP, "commission": COMMISSION,
                   "slippage": SLIPPAGE, "warmup_periods": WARMUP},
        "aggregate": aggregate,
        "per_ticker": results,
    }

    Path("results").mkdir(exist_ok=True)
    Path("results/credit_event_universe.json").write_text(
        json.dumps(out, indent=2, default=str))
    print(f"\n\nSaved -> results/credit_event_universe.json")
    print(f"OK: {len(ok)}/{len(tickers)}   Failed: {len(failed)} {aggregate['failed_tickers']}")
    if ok:
        print(f"DD reduced on {aggregate['n_dd_reduced']}/{len(ok)} "
              f"({aggregate['frac_dd_reduced']:.0%})   "
              f"mean reduction {aggregate['mean_dd_reduction_pp']}pp   "
              f"median {aggregate['median_dd_reduction_pp']}pp")


if __name__ == "__main__":
    main()
