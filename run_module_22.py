"""
run_module_22.py — REAL intraday gap-and-go / gap-fill backtest (LONG/FLAT only).

Cached 1-minute RTH bars (2020-2023) for AAPL, GE, SPY. One BacktestEngine config
(100k / 0.1% / 0.05%, warmup 30). Compares the gap-and-go (gap-UP) and gap-fill
(gap-DOWN) LONG variants to intraday buy & hold. Corrected intraday metrics.

DATA CAVEAT: bars are RTH-only, so the gap is today's first RTH open vs yesterday's
last RTH close, NOT a true premarket gap. See module_22_gap.py docstring.

Saves results/module_22.json.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_22_gap as m22
from run_module_05 import intraday_metrics, CAPITAL, WARMUP

TICKERS = ["AAPL", "GE", "SPY"]


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def run(name, make_fn, data):
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, make_fn(data), warmup_periods=WARMUP)
    base = eng.calculate_metrics()
    m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
    win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
    print(f"  {name:14s} ret={m['total_return']:>8.1%}  sharpe={m['sharpe_ratio']:>6.2f}  "
          f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>6.2f}  "
          f"win={win:>6}  trades={m['num_trades']}")
    return m


def main():
    results = {}
    for ticker in TICKERS:
        data = load_intraday_rth(ticker)
        print(f"\n[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")
        results[ticker] = {
            "buyhold":  run("buyhold",       _buyhold, data),
            "gap_go":   run("gap-and-go",    lambda d: m22.make_strategy(ticker, d, initial_capital=CAPITAL, mode="go"),   data),
            "gap_fill": run("gap-fill long", lambda d: m22.make_strategy(ticker, d, initial_capital=CAPITAL, mode="fill"), data),
        }

    Path("results").mkdir(exist_ok=True)
    out = Path("results/module_22.json")
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()
