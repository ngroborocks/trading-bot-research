"""
analyze_credit_event_universe.py — W1.3 backtest-only pass (no network).

Runs module_01a keyword EDGAR vs buy&hold through the SAME
BacktestEngine(100000, 0.001, 0.0005, warmup=30) for every pre-registered
universe ticker that ALREADY has both EDGAR 8-K cache AND price cache on disk.
No fetching here — purely reads caches and backtests. Saves
results/credit_event_universe.json.
"""

import json
import os
from pathlib import Path

import pandas as pd

from modules.universe_builder import all_tickers, sector_of
from modules.data_loader import load
from modules.news_loader import _load_cache
from modules.backtest_engine import BacktestEngine
from modules.strategies.long_term.module_01a_edgar_algo import make_strategy

CAP, COMMISSION, SLIPPAGE, WARMUP = 100_000, 0.001, 0.0005, 30
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def has_price_cache(t):
    return os.path.exists(os.path.join(DATA_DIR, f"{t.upper()}.parquet"))


def has_edgar_cache(t):
    f = _load_cache("edgar", t)
    return (not f.empty) and len(f) > 0


def run_one(ticker):
    rec = {"ticker": ticker, "sector": sector_of(ticker)}
    data = load(ticker)
    filings = _load_cache("edgar", ticker)
    rec["price_rows"] = int(len(data))
    rec["price_start"] = str(data.index.min().date())
    rec["price_end"] = str(data.index.max().date())
    rec["edgar_filings"] = int(len(filings))
    rec["edgar_first"] = str(pd.to_datetime(filings["published_at"]).min().date())
    rec["edgar_last"] = str(pd.to_datetime(filings["published_at"]).max().date())

    strat = make_strategy(ticker, data, initial_capital=CAP)
    e01 = BacktestEngine(CAP, COMMISSION, SLIPPAGE)
    e01.run(data, strat, warmup_periods=WARMUP)
    m01 = e01.calculate_metrics()

    fp = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))
    ebh = BacktestEngine(CAP, COMMISSION, SLIPPAGE)
    ebh.run(data, lambda h, i: fp, warmup_periods=WARMUP)
    mbh = ebh.calculate_metrics()

    dd01, ddbh = m01["max_drawdown"], mbh["max_drawdown"]
    rec["module_01a"] = m01
    rec["buyhold"] = mbh
    rec["maxDD_01a"] = dd01
    rec["maxDD_buyhold"] = ddbh
    rec["dd_reduction_pp"] = round((abs(ddbh) - abs(dd01)) * 100, 2)
    rec["dd_reduced"] = bool(rec["dd_reduction_pp"] > 0)
    rec["status"] = "ok"
    return rec


def main():
    universe = all_tickers()
    ready = [t for t in universe if has_price_cache(t) and has_edgar_cache(t)]
    skipped = [t for t in universe if t not in ready]
    print(f"Universe: {len(universe)} | ready (both caches): {len(ready)} | skipped: {len(skipped)}")
    print(f"  ready  : {ready}")
    print(f"  skipped: {skipped}\n")

    results = []
    for t in ready:
        rec = run_one(t)
        results.append(rec)
        print(f"  {t:5s} ({rec['sector']:14s})  01a maxDD={rec['maxDD_01a']:>7.1%}  "
              f"B&H maxDD={rec['maxDD_buyhold']:>7.1%}  red={rec['dd_reduction_pp']:>6.2f}pp  "
              f"01a_ret={rec['module_01a']['total_return']:>8.1%}  "
              f"01a_sharpe={rec['module_01a']['sharpe_ratio']:>5.2f}  "
              f"01a_calmar={rec['module_01a']['calmar_ratio']}")

    reductions = [r["dd_reduction_pp"] for r in results]
    reduced = [r for r in results if r["dd_reduced"]]
    rs = sorted(reductions)
    n = len(rs)
    median = rs[n // 2] if n % 2 else (rs[n // 2 - 1] + rs[n // 2]) / 2

    aggregate = {
        "n_universe": len(universe),
        "n_ok": len(results),
        "n_skipped": len(skipped),
        "skipped_tickers": skipped,
        "n_dd_reduced": len(reduced),
        "frac_dd_reduced": round(len(reduced) / len(results), 4),
        "mean_dd_reduction_pp": round(sum(reductions) / len(reductions), 2),
        "median_dd_reduction_pp": round(median, 2),
        "min_dd_reduction_pp": min(reductions),
        "max_dd_reduction_pp": max(reductions),
    }

    out = {
        "preregistered_criteria": (
            "Large-cap US names selected EX-ANTE by sector membership in "
            "credit-event-prone sectors (financials, industrials, energy, "
            "transportation, retail/consumer-cyclical). List fixed in "
            "modules/universe_builder.py before any backtest. Selection by "
            "SECTOR, not by knowing which names had distress."
        ),
        "engine": {"initial_capital": CAP, "commission": COMMISSION,
                   "slippage": SLIPPAGE, "warmup_periods": WARMUP},
        "aggregate": aggregate,
        "per_ticker": results,
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/credit_event_universe.json").write_text(json.dumps(out, indent=2, default=str))

    print(f"\nSaved -> results/credit_event_universe.json")
    print(f"DD reduced on {len(reduced)}/{len(results)} ({aggregate['frac_dd_reduced']:.0%})  "
          f"mean {aggregate['mean_dd_reduction_pp']}pp  median {aggregate['median_dd_reduction_pp']}pp")


if __name__ == "__main__":
    main()
