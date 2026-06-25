"""
run_module_05.py — REAL intraday technical backtest (VWAP/RSI/MACD/EMA crossover).

Uses cached 1-minute bars (2020-2023, RTH only) for AAPL, GE, SPY. One
BacktestEngine config (100k / 0.1% / 0.05%). Compares module_05 to intraday
buy & hold. Saves results/module_05.json.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_05_intraday_tech as m05

TICKERS = ["AAPL", "GE", "SPY"]
CAPITAL = 100_000
WARMUP = 30
BARS_PER_YEAR = 252 * 390   # ~390 RTH minutes/day -> correct intraday annualization
RF = 0.04


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def intraday_metrics(equity, n_trades, win_rate):
    """Correctly-annualized intraday metrics (the engine assumes 252 daily bars)."""
    eq = pd.Series(equity, dtype=float)
    ret = eq.pct_change().dropna()
    total = float(eq.iloc[-1] / eq.iloc[0] - 1)
    ann = (1 + total) ** (BARS_PER_YEAR / len(eq)) - 1
    excess = ret - RF / BARS_PER_YEAR
    sharpe = float(excess.mean() / excess.std() * np.sqrt(BARS_PER_YEAR)) if excess.std() > 0 else 0.0
    dd = (eq - eq.cummax()) / eq.cummax()
    max_dd = float(dd.min())
    calmar = float(ann / abs(max_dd)) if max_dd != 0 else float("nan")
    return {"total_return": round(total, 4), "annualised_return": round(float(ann), 4),
            "sharpe_ratio": round(sharpe, 4), "max_drawdown": round(max_dd, 4),
            "calmar_ratio": round(calmar, 4) if calmar == calmar else float("nan"),
            "win_rate": round(win_rate, 4) if win_rate == win_rate else float("nan"),
            "num_trades": n_trades}


def main():
    results = {}
    for ticker in TICKERS:
        data = load_intraday_rth(ticker)
        print(f"[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")
        results[ticker] = {}
        for name, factory in [("buyhold", _buyhold),
                              ("05", lambda d: m05.make_strategy(ticker, d, initial_capital=CAPITAL))]:
            eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
            eng.run(data, factory(data), warmup_periods=WARMUP)
            base = eng.calculate_metrics()
            m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
            results[ticker][name] = m
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"  {name:8s} ret={m['total_return']:>8.1%}  sharpe(corr)={m['sharpe_ratio']:>6.2f}  "
                  f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>6.2f}  "
                  f"win={win:>5}  trades={m['num_trades']}")

    out = Path("results/module_05.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
