"""
run_module_04.py — backtest module_04 (TF-IDF+LogReg EDGAR) vs 01a on AAPL, GE.

One BacktestEngine config (100k / 0.1% / 0.05%). Variants:
    buyhold   reference
    01a       keyword EDGAR baseline
    04        TF-IDF + Logistic Regression EDGAR signal
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_04_tfidf as m04

TICKERS = ["AAPL", "GE"]
CAPITAL = 100_000
WARMUP = 30


def main():
    results = {}
    for ticker in TICKERS:
        data = load(ticker)
        results[ticker] = {}
        variants = {
            "buyhold": lambda: (lambda h, i: max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))),
            "01a":     lambda: m01a.make_strategy(ticker, data, initial_capital=CAPITAL),
            "04":      lambda: m04.make_strategy(ticker, data, initial_capital=CAPITAL),
        }
        for name, factory in variants.items():
            try:
                eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
                eng.run(data, factory(), warmup_periods=WARMUP)
                m = eng.calculate_metrics()
                results[ticker][name] = m
                win = m["win_rate"] if m["win_rate"] == m["win_rate"] else float("nan")
                print(f"[{ticker:4s}] {name:8s} ret={m['total_return']:>9.1%}  "
                      f"sharpe={m['sharpe_ratio']:>5.2f}  maxDD={m['max_drawdown']:>7.1%}  "
                      f"calmar={m['calmar_ratio']:>5.2f}  win={win:>5}  trades={m['num_trades']}")
            except Exception as e:
                results[ticker][name] = {"error": f"{type(e).__name__}: {e}"}
                print(f"[{ticker:4s}] {name:8s} ERROR -> {type(e).__name__}: {e}")

    out = Path("results/module_04.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out}")


if __name__ == "__main__":
    main()
