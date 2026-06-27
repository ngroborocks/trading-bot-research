"""run_module_40.py — power-hour backtest, 0bps vs 15bps (completes WS2 F57)."""
import json
import os

from modules.intraday_loader import load_intraday_rth
from modules.backtest_engine import BacktestEngine
from modules.strategies.intraday.module_40_power_hour import make_strategy
from run_module_05 import intraday_metrics

TICKERS = [t for t in ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
           if os.path.exists(f"data/intraday/1Min/{t}.parquet")]


def bt(ticker, comm, slip):
    data = load_intraday_rth(ticker)
    eng = BacktestEngine(100_000, commission=comm, slippage=slip)
    eng.run(data, make_strategy(ticker, data), warmup_periods=30)
    base = eng.calculate_metrics()
    m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
    m["num_trades"] = base["num_trades"]
    return m


def main():
    out = {}
    for t in TICKERS:
        out[t] = {"cost_15bps": bt(t, 0.001, 0.0005), "cost_0bps": bt(t, 0.0, 0.0)}
        out[t]["num_trades"] = out[t]["cost_15bps"]["num_trades"]
        c0, c15 = out[t]["cost_0bps"], out[t]["cost_15bps"]
        print(f"{t}: 0bps {c0['total_return']:+.0%}/{c0['sharpe_ratio']:.2f}  "
              f"15bps {c15['total_return']:+.0%}/{c15['sharpe_ratio']:.2f}  trades={out[t]['num_trades']}")
    json.dump(out, open("results/module_40.json", "w"), indent=2, default=str)
    print("Saved -> results/module_40.json")


if __name__ == "__main__":
    main()
