"""
run_module_09.py — expanded multi-source news (adds Benzinga) vs module_03 vs 01a on AAPL.

First run scores AAPL Benzinga news (~14k items) with FinBERT on the 4070 Ti.
Saves results/module_09.json.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.long_term import module_09_expanded_news as m09

TICKER = "AAPL"
CAPITAL = 100_000
WARMUP = 30


def main():
    data = load(TICKER)
    variants = {
        "buyhold":  lambda: (lambda h, i: max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))),
        "01a":      lambda: m01a.make_strategy(TICKER, data, initial_capital=CAPITAL),
        "03_3src":  lambda: m03.make_strategy(TICKER, data, sources=("edgar", "gdelt", "nyt"), initial_capital=CAPITAL),
        "09_4src":  lambda: m09.make_strategy(TICKER, data, initial_capital=CAPITAL),
    }
    results = {}
    for name, factory in variants.items():
        eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
        eng.run(data, factory(), warmup_periods=WARMUP)
        m = eng.calculate_metrics()
        results[name] = m
        win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
        print(f"{name:9s} ret={m['total_return']:>9.1%}  sharpe={m['sharpe_ratio']:>5.2f}  "
              f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>5.2f}  "
              f"win={win:>5}  trades={m['num_trades']}")

    out = Path("results/module_09.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({TICKER: results}, indent=2, default=str))
    print(f"\nSaved -> {out}")


if __name__ == "__main__":
    main()
