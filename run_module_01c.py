"""
run_module_01c.py — backtest module_01c (three submodules) vs the 01a baseline.

Runs every variant through ONE BacktestEngine config (capital=100k, comm=0.001,
slippage=0.0005) on AAPL and GE, prints a comparison table, and dumps results
to results/module_01c_v2.json for the RESEARCH_NOTES writeup.
(results/module_01c.json = the F09 run: cover-page text, v1 models. Kept, not overwritten.)

Variants:
    buyhold   reference (always fully invested)
    01a       keyword EDGAR baseline (validated)
    01c-i     fine-tuned FinBERT
    01c-ii    DistilBERT classifier
    01c-iii   Claude reasoning (skipped gracefully if ANTHROPIC_API_KEY absent)
"""

import json
import sys
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_01c_edgar_ml as m01c

TICKERS = ["AAPL", "GE"]
CAPITAL = 100_000
WARMUP = 30
VARIANTS = ["buyhold", "01a", "01c-i", "01c-ii", "01c-iii"]
if "--no-claude" in sys.argv:          # T26: skip the paid Claude scorer unless the boss says GO
    VARIANTS = [v for v in VARIANTS if v != "01c-iii"]


def make_strategy(name: str, ticker: str, data):
    """Return a strategy function for the given variant on the given ticker."""
    if name == "buyhold":
        shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
        return lambda history, idx: shares
    if name == "01a":
        return m01a.make_strategy(ticker, data, initial_capital=CAPITAL)
    if name == "01c-i":
        return m01c.make_strategy(ticker, data, scorer="finbert", initial_capital=CAPITAL)
    if name == "01c-ii":
        return m01c.make_strategy(ticker, data, scorer="distilbert", initial_capital=CAPITAL)
    if name == "01c-iii":
        return m01c.make_strategy(ticker, data, scorer="claude", initial_capital=CAPITAL)
    raise ValueError(name)


def main():
    results = {}
    for ticker in TICKERS:
        data = load(ticker)
        results[ticker] = {}
        for name in VARIANTS:
            try:
                eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
                eng.run(data, make_strategy(name, ticker, data), warmup_periods=WARMUP)
                m = eng.calculate_metrics()
                results[ticker][name] = m
                win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
                print(f"[{ticker:4s}] {name:8s} ret={m['total_return']:>9.1%}  "
                      f"sharpe={m['sharpe_ratio']:>5.2f}  maxDD={m['max_drawdown']:>7.1%}  "
                      f"calmar={m['calmar_ratio']:>5.2f}  win={win:>5}  trades={m['num_trades']}")
            except Exception as e:
                results[ticker][name] = {"error": f"{type(e).__name__}: {e}"}
                print(f"[{ticker:4s}] {name:8s} SKIPPED -> {type(e).__name__}: {e}")

    out = Path("results/module_01c_v2.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")
    _print_table(results)


def _print_table(results):
    print("\n" + "=" * 74)
    print("module_01c comparison (engine: 100k / 0.1% comm / 0.05% slip)")
    print("=" * 74)
    for ticker, variants in results.items():
        print(f"\n{ticker}")
        print(f"  {'variant':9s} {'return':>9s} {'sharpe':>7s} {'maxDD':>8s} "
              f"{'calmar':>7s} {'trades':>7s}")
        for name, m in variants.items():
            if "error" in m:
                print(f"  {name:9s} SKIPPED ({m['error'][:45]})")
                continue
            print(f"  {name:9s} {m['total_return']:>8.1%} {m['sharpe_ratio']:>7.2f} "
                  f"{m['max_drawdown']:>7.1%} {m['calmar_ratio']:>7.2f} {m['num_trades']:>7d}")


if __name__ == "__main__":
    main()
