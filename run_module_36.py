"""
run_module_36.py — REAL intraday backtest of the Cup-and-Handle breakout strategy.

Uses cached 1-minute bars (2020-2023, RTH only). Tests every ticker whose cache
exists among [AAPL, GE, SPY, TSLA, NVDA]. Each backtest runs TWICE for cost
sensitivity:
    (a) DEFAULT cost  : commission=0.001, slippage=0.0005  -> "cost_15bps"
    (b) ZERO cost     : commission=0.0,   slippage=0.0      -> "cost_0bps"
warmup_periods=30. Corrected intraday metrics via run_module_05.intraday_metrics.
Compares to intraday buy & hold (always long). Saves results/module_36.json.
"""

import json
import os
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_36_cup_handle as m36
from run_module_05 import intraday_metrics   # reuse the corrected-metrics helper

ALL_TICKERS = ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
CAPITAL = 100_000
WARMUP = 30
COSTS = {"cost_15bps": dict(commission=0.001, slippage=0.0005),
         "cost_0bps":  dict(commission=0.0,   slippage=0.0)}


def _present_tickers():
    return [t for t in ALL_TICKERS
            if os.path.exists(f"data/intraday/1Min/{t}.parquet")]


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def main():
    results = {}
    for ticker in _present_tickers():
        data = load_intraday_rth(ticker)
        print(f"[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")
        results[ticker] = {}

        # Buy & hold (default cost) for reference.
        eng = BacktestEngine(initial_capital=CAPITAL, **COSTS["cost_15bps"])
        eng.run(data, _buyhold(data), warmup_periods=WARMUP)
        base = eng.calculate_metrics()
        bh = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
        results[ticker]["buyhold_15bps"] = bh
        print(f"  buyhold  ret={bh['total_return']:>8.1%}  sharpe={bh['sharpe_ratio']:>6.2f}")

        # Strategy under both cost regimes.
        strat = m36.make_strategy(ticker, data, initial_capital=CAPITAL)
        num_trades = None
        for cost_name, cost_kw in COSTS.items():
            eng = BacktestEngine(initial_capital=CAPITAL, **cost_kw)
            eng.run(data, strat, warmup_periods=WARMUP)
            base = eng.calculate_metrics()
            m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
            results[ticker][cost_name] = m
            num_trades = base["num_trades"]
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"  {cost_name:10s} ret={m['total_return']:>8.1%}  "
                  f"sharpe={m['sharpe_ratio']:>6.2f}  maxDD={m['max_drawdown']:>7.1%}  "
                  f"win={win:>5}  trades={m['num_trades']}")
        results[ticker]["num_trades"] = num_trades

    out = Path("results/module_36.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
