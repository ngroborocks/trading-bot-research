"""
run_module_0607.py — intraday news (06) and combined (07) backtests on AAPL.

AAPL-only (GDELT/NYT news cached for AAPL only). Corrected intraday metrics
(bars/year ~ 98,280). Saves results/module_06.json and results/module_07.json.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.intraday import module_05_intraday_tech as m05
from modules.strategies.intraday import module_06_intraday_news as m06
from modules.strategies.intraday import module_07_intraday_combined as m07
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
    print(f"  {name:8s} ret={m['total_return']:>8.1%}  sharpe(corr)={m['sharpe_ratio']:>6.2f}  "
          f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>6.2f}  "
          f"win={win:>5}  trades={m['num_trades']}")
    return m


def main():
    data = load_intraday_rth(TICKER)
    print(f"[{TICKER}] {len(data):,} RTH 1-min bars "
          f"{data.index[0].date()} -> {data.index[-1].date()}")

    bh = run("buyhold", _buyhold, data)
    m05r = run("05 tech", lambda d: m05.make_strategy(TICKER, d, initial_capital=CAPITAL), data)
    m06r = run("06 news", lambda d: m06.make_strategy(TICKER, d, initial_capital=CAPITAL), data)
    m07r = run("07 combo", lambda d: m07.make_strategy(TICKER, d, initial_capital=CAPITAL), data)

    Path("results").mkdir(exist_ok=True)
    Path("results/module_06.json").write_text(json.dumps({TICKER: {"buyhold": bh, "06": m06r}}, indent=2, default=str))
    Path("results/module_07.json").write_text(json.dumps({TICKER: {"buyhold": bh, "05": m05r, "06": m06r, "07": m07r}}, indent=2, default=str))
    print("\nSaved -> results/module_06.json, results/module_07.json")


if __name__ == "__main__":
    main()
