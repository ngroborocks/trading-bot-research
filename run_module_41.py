"""
run_module_41.py — REAL intraday backtest of the THREE-BAR PLAY continuation.

Uses cached 1-minute bars (2020-2023, RTH only) for whichever of AAPL/GE/SPY are
cached. Each strategy is run through the SAME BacktestEngine TWICE for a
cost-sensitivity read:
    cost_15bps : commission=0.001, slippage=0.0005  (the default 15bps cost wall)
    cost_0bps  : commission=0.0,   slippage=0.0      (frictionless edge check)
warmup_periods=30. Compares module_41 to intraday buy & hold (always long).
Corrected intraday metrics via run_module_05.intraday_metrics.
Saves results/module_41.json.
"""

import json
import os
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_41_three_bar_play as m41
from run_module_05 import intraday_metrics   # reuse the corrected-metrics helper

ALL_TICKERS = ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
CAPITAL = 100_000
WARMUP = 30

COSTS = {
    "cost_15bps": dict(commission=0.001, slippage=0.0005),
    "cost_0bps":  dict(commission=0.0,   slippage=0.0),
}


def _cached_tickers():
    base = Path("data/intraday/1Min")
    return [t for t in ALL_TICKERS if (base / f"{t}.parquet").exists()]


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def _run(data, factory, cost_kwargs):
    eng = BacktestEngine(initial_capital=CAPITAL, **cost_kwargs)
    eng.run(data, factory(data), warmup_periods=WARMUP)
    base = eng.calculate_metrics()
    return intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])


def main():
    tickers = _cached_tickers()
    print(f"Cached tickers: {tickers}")
    results = {}

    for ticker in tickers:
        data = load_intraday_rth(ticker)
        print(f"\n[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")

        # buy & hold (always long) — also costed both ways for a fair reference.
        bh = {c: _run(data, _buyhold, kw) for c, kw in COSTS.items()}

        # three-bar play strategy.
        strat = {c: _run(data, lambda d: m41.make_strategy(ticker, d, initial_capital=CAPITAL), kw)
                 for c, kw in COSTS.items()}

        results[ticker] = {
            "cost_15bps": strat["cost_15bps"],
            "cost_0bps":  strat["cost_0bps"],
            "num_trades": strat["cost_15bps"]["num_trades"],
            "buyhold_15bps": bh["cost_15bps"],
            "buyhold_0bps":  bh["cost_0bps"],
        }

        for label, m in [("3barplay 0bps", strat["cost_0bps"]),
                         ("3barplay15bps", strat["cost_15bps"]),
                         ("buyhold  15bps", bh["cost_15bps"])]:
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"  {label:14s} ret={m['total_return']:>8.1%}  "
                  f"sharpe(corr)={m['sharpe_ratio']:>6.2f}  maxDD={m['max_drawdown']:>7.1%}  "
                  f"calmar={m['calmar_ratio']:>6.2f}  win={win:>6}  trades={m['num_trades']}")

    out = Path("results/module_41.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
