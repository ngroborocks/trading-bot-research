"""
run_module_03.py — multi-source news sentiment (FinBERT) on AAPL.

Tests Finding 04's question: does adding GDELT + NYT to EDGAR improve the signal?
GDELT/NYT are AAPL-only, so this module is AAPL-only.

Variants (one BacktestEngine config: 100k / 0.1% / 0.05%):
    buyhold     reference
    01a         EDGAR keyword baseline (for cross-module comparison)
    03-edgar    FinBERT sentiment, EDGAR only
    03-news     FinBERT sentiment, GDELT + NYT only
    03-all      FinBERT sentiment, EDGAR + GDELT + NYT
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_03_multisource_news as m03

TICKER = "AAPL"
CAPITAL = 100_000
WARMUP = 30


def main():
    data = load(TICKER)
    variants = {
        "buyhold":  lambda: (lambda h, i: max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))),
        "01a":      lambda: m01a.make_strategy(TICKER, data, initial_capital=CAPITAL),
        "03-edgar": lambda: m03.make_strategy(TICKER, data, sources=("edgar",), initial_capital=CAPITAL),
        "03-news":  lambda: m03.make_strategy(TICKER, data, sources=("gdelt", "nyt"), initial_capital=CAPITAL),
        "03-all":   lambda: m03.make_strategy(TICKER, data, sources=("edgar", "gdelt", "nyt"), initial_capital=CAPITAL),
    }

    results = {}
    for name, factory in variants.items():
        try:
            eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
            eng.run(data, factory(), warmup_periods=WARMUP)
            m = eng.calculate_metrics()
            results[name] = m
            win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
            print(f"{name:9s} ret={m['total_return']:>9.1%}  sharpe={m['sharpe_ratio']:>5.2f}  "
                  f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>5.2f}  "
                  f"win={win:>5}  trades={m['num_trades']}")
        except Exception as e:
            results[name] = {"error": f"{type(e).__name__}: {e}"}
            print(f"{name:9s} ERROR -> {type(e).__name__}: {e}")

    out = Path("results/module_03.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({TICKER: results}, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
