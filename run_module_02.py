"""
run_module_02.py — backtest module_02 momentum submodules on AAPL, GE, SPY.

One BacktestEngine config (100k / 0.1% comm / 0.05% slip). Compares:
    buyhold   reference (always fully invested)
    02a       12-1 time-series momentum
    02b       z-score mean reversion (20d)
    02c       ADX(14) trend filter
Saves results/module_02.json and prints a comparison table.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_02b_meanrev as m02b
from modules.strategies.long_term import module_02c_adx as m02c

TICKERS = ["AAPL", "GE", "SPY"]
CAPITAL = 100_000

# (factory, warmup) per variant
VARIANTS = {
    "buyhold": (None, 1),
    "02a":     (m02a.make_strategy, 252),
    "02b":     (m02b.make_strategy, 20),
    "02c":     (m02c.make_strategy, 28),
}


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def main():
    results = {}
    for ticker in TICKERS:
        data = load(ticker)
        results[ticker] = {}
        for name, (factory, warmup) in VARIANTS.items():
            try:
                strat = _buyhold(data) if factory is None else \
                    factory(ticker, data, initial_capital=CAPITAL)
                eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
                eng.run(data, strat, warmup_periods=warmup)
                m = eng.calculate_metrics()
                results[ticker][name] = m
                win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
                print(f"[{ticker:4s}] {name:8s} ret={m['total_return']:>9.1%}  "
                      f"sharpe={m['sharpe_ratio']:>5.2f}  maxDD={m['max_drawdown']:>7.1%}  "
                      f"calmar={m['calmar_ratio']:>5.2f}  win={win:>5}  trades={m['num_trades']}")
            except Exception as e:
                results[ticker][name] = {"error": f"{type(e).__name__}: {e}"}
                print(f"[{ticker:4s}] {name:8s} ERROR -> {type(e).__name__}: {e}")

    out = Path("results/module_02.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")
    _print_table(results)


def _print_table(results):
    print("\n" + "=" * 74)
    print("module_02 comparison (engine: 100k / 0.1% comm / 0.05% slip)")
    print("=" * 74)
    for ticker, variants in results.items():
        print(f"\n{ticker}")
        print(f"  {'variant':9s} {'return':>9s} {'sharpe':>7s} {'maxDD':>8s} "
              f"{'calmar':>7s} {'trades':>7s}")
        for name, m in variants.items():
            if "error" in m:
                print(f"  {name:9s} ERROR ({m['error'][:45]})")
                continue
            print(f"  {name:9s} {m['total_return']:>8.1%} {m['sharpe_ratio']:>7.2f} "
                  f"{m['max_drawdown']:>7.1%} {m['calmar_ratio']:>7.2f} {m['num_trades']:>7d}")


if __name__ == "__main__":
    main()
