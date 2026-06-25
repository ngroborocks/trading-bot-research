"""
run_phase_e.py — out-of-sample validation (Phase E1).

The hold-out (>= 2024-01-01) is touched here for the FIRST time. Each top
strategy is run as ONE continuous causal backtest over its full history
(allow_holdout=True); the equity curve is then split at 2024-01-01 into
in-sample vs out-of-sample sub-periods and metrics computed on each. Because the
strategies are causal, the in-sample sub-period is identical to the development
backtests — only the post-2024 tail is new.

Daily strategies only (the project backbone). Intraday OOS would need 2024+
minute bars + Benzinga news (not fetched) — noted as future work.
"""

import json
from pathlib import Path

import pandas as pd

from modules import portfolio_engine as pe
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a

CAPITAL = 100_000
HOLDOUT = pd.Timestamp("2024-01-01")


def buyhold_make(ticker):
    def make(data):
        shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
        return lambda h, i: shares
    return make


def split_metrics(ret):
    ins = ret[ret.index < HOLDOUT]
    oos = ret[ret.index >= HOLDOUT]
    return pe.metrics_from_returns(ins), pe.metrics_from_returns(oos), len(oos)


def main():
    # (name, make_fn, ticker, warmup)
    strategies = [
        ("02a_SPY_momentum", lambda d: m02a.make_strategy("SPY", d, initial_capital=CAPITAL), "SPY", 252),
        ("02a_AAPL_momentum", lambda d: m02a.make_strategy("AAPL", d, initial_capital=CAPITAL), "AAPL", 252),
        ("01a_GE_edgar", lambda d: m01a.make_strategy("GE", d, initial_capital=CAPITAL), "GE", 30),
        ("01a_AAPL_edgar", lambda d: m01a.make_strategy("AAPL", d, initial_capital=CAPITAL), "AAPL", 30),
        ("buyhold_SPY", buyhold_make("SPY"), "SPY", 1),
        ("buyhold_GE", buyhold_make("GE"), "GE", 1),
    ]

    rets = {}
    results = {}
    print(f"{'strategy':20s} | {'IN-SAMPLE (<2024)':>26s} | {'OUT-OF-SAMPLE (>=2024)':>26s}")
    print(f"{'':20s} | {'Sharpe':>7s} {'MaxDD':>8s} {'Calmar':>8s} | {'Sharpe':>7s} {'MaxDD':>8s} {'Calmar':>8s}")
    for name, make, ticker, warmup in strategies:
        ret, _ = pe.sleeve_returns(make, ticker, warmup=warmup, allow_holdout=True)
        rets[(name, ticker)] = ret
        ins, oos, n = split_metrics(ret)
        results[name] = {"in_sample": ins, "out_of_sample": oos, "oos_days": n}
        print(f"{name:20s} | {ins['sharpe_ratio']:>7.2f} {ins['max_drawdown']:>7.1%} {ins['calmar_ratio']:>8.2f} "
              f"| {oos['sharpe_ratio']:>7.2f} {oos['max_drawdown']:>7.1%} {oos['calmar_ratio']:>8.2f}")

    # Combo 1 equal-weight (the best in-sample portfolio)
    combo = pe.run_portfolio({
        "02a_SPY": rets[("02a_SPY_momentum", "SPY")],
        "01a_GE": rets[("01a_GE_edgar", "GE")],
    }, pe.allocator_equal)
    ins, oos, n = split_metrics(combo["returns"])
    results["combo1_equal"] = {"in_sample": ins, "out_of_sample": oos, "oos_days": n}
    print(f"{'combo1_equal':20s} | {ins['sharpe_ratio']:>7.2f} {ins['max_drawdown']:>7.1%} {ins['calmar_ratio']:>8.2f} "
          f"| {oos['sharpe_ratio']:>7.2f} {oos['max_drawdown']:>7.1%} {oos['calmar_ratio']:>8.2f}")

    oos_start = min(r[r.index >= HOLDOUT].index.min() for r in rets.values())
    oos_end = max(r.index.max() for r in rets.values())
    print(f"\nOOS window: {oos_start.date()} .. {oos_end.date()}")
    Path("results").mkdir(exist_ok=True)
    Path("results/phase_e.json").write_text(json.dumps(results, indent=2, default=str))
    print("Saved -> results/phase_e.json")


if __name__ == "__main__":
    main()
