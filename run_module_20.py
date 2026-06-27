"""
run_module_20.py — VWAP reclaim/reject intraday backtest (long/flat only).

Uses cached 1-minute bars (2020-2023, RTH only) for AAPL, GE, SPY. One
BacktestEngine config (100k / 0.1% / 0.05%, warmup 30). Compares module_20 to
intraday buy & hold. Reuses intraday_metrics from run_module_05. Saves
results/module_20.json.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_20_vwap_reclaim as m20
from run_module_05 import intraday_metrics

TICKERS = ["AAPL", "GE", "SPY"]
CAPITAL = 100_000
WARMUP = 30


def _buyhold(data):
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    return lambda history, idx: shares


def main():
    results = {}
    for ticker in TICKERS:
        data = load_intraday_rth(ticker)
        print(f"[{ticker}] {len(data):,} RTH 1-min bars "
              f"{data.index[0].date()} -> {data.index[-1].date()}")
        results[ticker] = {}
        for name, factory in [("buyhold", _buyhold),
                              ("20", lambda d: m20.make_strategy(ticker, d, initial_capital=CAPITAL))]:
            eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
            eng.run(data, factory(data), warmup_periods=WARMUP)
            base = eng.calculate_metrics()
            m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
            results[ticker][name] = m
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"  {name:8s} ret={m['total_return']:>8.1%}  sharpe(corr)={m['sharpe_ratio']:>6.2f}  "
                  f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>6.2f}  "
                  f"win={win:>6}  trades={m['num_trades']}")

    out = Path("results/module_20.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
