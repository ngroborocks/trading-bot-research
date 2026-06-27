"""
run_module_37.py — REAL intraday backtest of the inside-bar breakout strategy.

Dual-cost (cost-sensitivity F22 wall):
    (a) DEFAULT cost = BacktestEngine(100k, commission=0.001, slippage=0.0005)
    (b) ZERO    cost = BacktestEngine(100k, commission=0.0,   slippage=0.0)
warmup=30. Corrected intraday metrics via run_module_05.intraday_metrics.
Compares to intraday buy & hold. Also reports outside-bar continuation stats.
Saves results/module_37.json.
"""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_37_inside_outside_bar as m37
from run_module_05 import intraday_metrics

ALL_TICKERS = ["AAPL", "GE", "SPY", "TSLA", "NVDA"]
CAPITAL = 100_000
WARMUP = 30


def _cache_exists(t):
    return os.path.exists(f"data/intraday/1Min/{t}.parquet")


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def outside_bar_continuation(data):
    """Diagnostic (not traded): how often an outside bar (expansion: High>prior
    High AND Low<prior Low) precedes CONTINUATION on the next bar, defined as the
    next bar closing in the SAME direction as the outside bar's own close-vs-open.
    Day-boundary aware (next bar must be in the same session)."""
    o = data["Open"].to_numpy(float) if "Open" in data.columns else data["Close"].to_numpy(float)
    h = data["High"].to_numpy(float)
    l = data["Low"].to_numpy(float)
    c = data["Close"].to_numpy(float)
    n = len(c)
    day = pd.Series(data.index).dt.normalize().to_numpy()

    prev_h = np.r_[np.nan, h[:-1]]
    prev_l = np.r_[np.nan, l[:-1]]
    outside = (h > prev_h) & (l < prev_l)
    outside[0] = False

    n_outside = 0
    n_cont = 0
    n_outside_up = 0
    n_cont_up = 0
    for i in range(n - 1):
        if not outside[i]:
            continue
        if day[i + 1] != day[i]:   # next bar is a new session -> skip
            continue
        n_outside += 1
        bar_up = c[i] >= o[i]
        next_up = c[i + 1] >= c[i]
        cont = (bar_up and next_up) or ((not bar_up) and (not next_up))
        if cont:
            n_cont += 1
        if bar_up:
            n_outside_up += 1
            if next_up:
                n_cont_up += 1
    return {
        "n_outside_bars": int(n_outside),
        "continuation_rate": round(n_cont / n_outside, 4) if n_outside else float("nan"),
        "n_outside_up": int(n_outside_up),
        "up_continuation_rate": round(n_cont_up / n_outside_up, 4) if n_outside_up else float("nan"),
    }


def main():
    tickers = [t for t in ALL_TICKERS if _cache_exists(t)]
    print(f"Cached tickers: {tickers}")
    results = {}
    for ticker in tickers:
        data = load_intraday_rth(ticker)
        print(f"\n[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")

        ob = outside_bar_continuation(data)
        print(f"  outside bars: {ob['n_outside_bars']:,}  continuation={ob['continuation_rate']}  "
              f"(up-bar continuation={ob['up_continuation_rate']})")

        entry = {"outside_bar_stats": ob}

        # Strategy under both cost regimes.
        cost_regimes = [
            ("cost_15bps", 0.001, 0.0005),
            ("cost_0bps", 0.0, 0.0),
        ]
        num_trades = None
        for key, comm, slip in cost_regimes:
            eng = BacktestEngine(initial_capital=CAPITAL, commission=comm, slippage=slip)
            eng.run(data, m37.make_strategy(ticker, data, initial_capital=CAPITAL), warmup_periods=WARMUP)
            base = eng.calculate_metrics()
            m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
            entry[key] = m
            num_trades = m["num_trades"]
            print(f"  {key:11s} ret={m['total_return']:>9.2%}  sharpe={m['sharpe_ratio']:>6.2f}  "
                  f"maxDD={m['max_drawdown']:>8.2%}  trades={m['num_trades']}")
        entry["num_trades"] = num_trades

        # Buy & hold (default cost) for comparison.
        eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
        eng.run(data, _buyhold(data), warmup_periods=WARMUP)
        base = eng.calculate_metrics()
        bh = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
        entry["buyhold"] = bh
        print(f"  {'buyhold':11s} ret={bh['total_return']:>9.2%}  sharpe={bh['sharpe_ratio']:>6.2f}  "
              f"maxDD={bh['max_drawdown']:>8.2%}")

        results[ticker] = entry

    out = Path("results/module_37.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
