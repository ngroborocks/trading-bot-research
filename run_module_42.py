"""
run_module_42.py — REAL intraday round-number-magnetism backtest (LONG/FLAT only).

Cached 1-minute RTH bars (2020-2023) for whichever of AAPL/GE/SPY/TSLA/NVDA are
cached. Each strategy is run through the SAME BacktestEngine config TWICE for
cost-sensitivity:
    (a) DEFAULT cost = commission 0.001, slippage 0.0005   (the 15bps cost wall)
    (b) ZERO    cost = commission 0.0,   slippage 0.0
warmup_periods=30. Corrected intraday metrics via run_module_05.intraday_metrics.
Compares to intraday buy & hold (always long).

Saves results/module_42.json as:
    {ticker: {"cost_15bps": metrics, "cost_0bps": metrics, "num_trades": n}}
"""

import json
import os
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_42_round_number as m42
from run_module_05 import intraday_metrics, CAPITAL, WARMUP

CANDIDATES = ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
DATA_DIR = Path("data/intraday/1Min")


def _cached_tickers():
    return [t for t in CANDIDATES if (DATA_DIR / f"{t}.parquet").exists()]


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def _run(make_fn, data, commission, slippage):
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, make_fn(data), warmup_periods=WARMUP)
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

        strat = lambda d: m42.make_strategy(ticker, d, initial_capital=CAPITAL)

        m15 = _run(strat, data, commission=0.001, slippage=0.0005)
        m0 = _run(strat, data, commission=0.0, slippage=0.0)
        bh15 = _run(_buyhold, data, commission=0.001, slippage=0.0005)
        bh0 = _run(_buyhold, data, commission=0.0, slippage=0.0)

        results[ticker] = {
            "cost_15bps": m15,
            "cost_0bps": m0,
            "num_trades": m15["num_trades"],
            "buyhold_15bps": bh15,
            "buyhold_0bps": bh0,
        }

        def _w(m):
            return m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")

        print(f"  round#  0bps  ret={m0['total_return']:>8.1%}  sharpe={m0['sharpe_ratio']:>6.2f}  "
              f"win={_w(m0):>6}  trades={m0['num_trades']}")
        print(f"  round# 15bps  ret={m15['total_return']:>8.1%}  sharpe={m15['sharpe_ratio']:>6.2f}  "
              f"win={_w(m15):>6}  trades={m15['num_trades']}")
        print(f"  buyhold 0bps  ret={bh0['total_return']:>8.1%}  sharpe={bh0['sharpe_ratio']:>6.2f}")
        print(f"  buyhold15bps  ret={bh15['total_return']:>8.1%}  sharpe={bh15['sharpe_ratio']:>6.2f}")

    Path("results").mkdir(exist_ok=True)
    out = Path("results/module_42.json")
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()
