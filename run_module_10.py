"""
run_module_10.py — true intraday news (timestamped Benzinga) vs daily-news (06) vs buyhold.

AAPL intraday (2020-2023, RTH). Corrected intraday metrics. Saves results/module_10.json.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_06_intraday_news as m06
from modules.strategies.intraday import module_10_intraday_news as m10
from run_module_05 import intraday_metrics, CAPITAL, WARMUP

TICKER = "AAPL"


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
          f"win={win:>5}  trades={m['num_trades']}")
    return m


def main():
    data = load_intraday_rth(TICKER)
    print(f"[{TICKER}] {len(data):,} RTH 1-min bars {data.index[0].date()} -> {data.index[-1].date()}")
    res = {
        "buyhold":   run("buyhold", _buyhold, data),
        "06_daily":  run("06 daily-news", lambda d: m06.make_strategy(TICKER, d, initial_capital=CAPITAL), data),
        "10_intraday": run("10 intraday-news", lambda d: m10.make_strategy(TICKER, d, initial_capital=CAPITAL), data),
    }
    Path("results").mkdir(exist_ok=True)
    Path("results/module_10.json").write_text(json.dumps({TICKER: res}, indent=2, default=str))
    print("\nSaved -> results/module_10.json")


if __name__ == "__main__":
    main()
