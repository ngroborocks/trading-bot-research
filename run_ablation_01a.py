"""
run_ablation_01a.py — frequency-only vs sentiment-only ablation of module_01a (GE).

Addresses the external review (F20): the "frequency-spike detector, not sentiment,
is the edge" claim was demonstrated for DistilBERT (zero score variance) but only
ASSERTED for the 01a keyword module itself. This decomposes 01a's composite
(kw_signal + freq_signal) and backtests each component on GE through the same engine.
"""

import json
from pathlib import Path

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.news_loader import _load_cache
from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table

CAP = 100_000
TICKER = "GE"


def main():
    data = load(TICKER)
    sig = _build_signal_table(_load_cache("edgar", TICKER), data.index, 30, 1.5)
    full_pos = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))

    def make(component):  # "full" | "freq_only" | "sentiment_only"
        def strat(history, idx):
            d = history.index[-1]
            if d not in sig.index:
                return full_pos
            kw, fq = float(sig.loc[d, "kw_signal"]), float(sig.loc[d, "freq_signal"])
            comp = {"full": kw + fq, "freq_only": fq, "sentiment_only": kw}[component]
            return 0 if comp < -0.1 else full_pos
        return strat

    out = {}
    for name, fn in [("buy&hold", lambda h, i: full_pos),
                     ("full (kw+freq)", make("full")),
                     ("freq_only", make("freq_only")),
                     ("sentiment_only", make("sentiment_only"))]:
        eng = BacktestEngine(initial_capital=CAP, commission=0.001, slippage=0.0005)
        eng.run(data, fn, warmup_periods=30)
        m = eng.calculate_metrics()
        out[name] = m
        print(f"  {name:18s} ret={m['total_return']:>9.1%}  sharpe={m['sharpe_ratio']:>5.2f}  "
              f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>5.2f}  trades={m['num_trades']}")

    Path("results/ablation_01a_GE.json").write_text(json.dumps(out, indent=2, default=str))
    print("\nSaved -> results/ablation_01a_GE.json")


if __name__ == "__main__":
    main()
