"""
run_module_39.py — REAL intraday backtest of the liquidity-sweep (stop-run)
reversal strategy.

Cached 1-minute bars (2020-2023, RTH only) for whichever of AAPL/GE/SPY/TSLA/NVDA
are present in data/intraday/1Min/. Each backtest runs TWICE through the same
engine config for cost-sensitivity:
    (a) DEFAULT cost = BacktestEngine(100k, commission=0.001, slippage=0.0005)  -> 15bps
    (b) ZERO    cost = BacktestEngine(100k, commission=0.0,   slippage=0.0)     -> 0bps
warmup_periods=30. Corrected intraday metrics via run_module_05.intraday_metrics.
Compares to intraday buy & hold (always long). Saves results/module_39.json as
    {ticker: {"cost_15bps": metrics, "cost_0bps": metrics, "num_trades": n}}.
"""

import json
import os
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_39_liquidity_sweep as m39
from run_module_05 import intraday_metrics   # reuse the corrected-metrics helper

CANDIDATES = ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
CAPITAL = 100_000
WARMUP = 30


def _present():
    base = Path("data/intraday/1Min")
    return [t for t in CANDIDATES if (base / f"{t}.parquet").exists()]


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def _run(data, factory, commission, slippage):
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, factory(data), warmup_periods=WARMUP)
    base = eng.calculate_metrics()
    return intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])


def main():
    tickers = _present()
    print(f"Tickers present: {tickers}")
    results = {}
    for ticker in tickers:
        data = load_intraday_rth(ticker)
        print(f"\n[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")

        strat = lambda d: m39.make_strategy(ticker, d, initial_capital=CAPITAL)

        bh_15 = _run(data, _buyhold, 0.001, 0.0005)
        bh_0 = _run(data, _buyhold, 0.0, 0.0)
        m_15 = _run(data, strat, 0.001, 0.0005)
        m_0 = _run(data, strat, 0.0, 0.0)

        results[ticker] = {
            "cost_15bps": m_15,
            "cost_0bps": m_0,
            "num_trades": m_15["num_trades"],
            "buyhold_15bps": bh_15,
            "buyhold_0bps": bh_0,
        }

        for label, m in [("m39 0bps", m_0), ("m39 15bps", m_15),
                         ("b&h 0bps", bh_0), ("b&h 15bps", bh_15)]:
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"  {label:10s} ret={m['total_return']:>9.2%}  sharpe={m['sharpe_ratio']:>7.2f}  "
                  f"maxDD={m['max_drawdown']:>8.2%}  win={win}  trades={m['num_trades']}")

    out = Path("results/module_39.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
