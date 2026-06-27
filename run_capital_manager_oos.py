"""
run_capital_manager_oos.py — capital manager out-of-sample test (W6.5 / F52).

Builds sleeves WITH the 2024+ hold-out, runs the manager + baselines over the full
continuous history, then splits each return stream at 2024-01-01 to compare
in-sample vs out-of-sample. Hold-out touched only here (Phase E discipline).
"""

import json
from pathlib import Path

import pandas as pd

from modules import portfolio_engine as pe
from modules.agents.capital_manager import run_capital_manager
from run_capital_manager import build_sleeves

HOLDOUT = pd.Timestamp("2024-01-01")


def split(ret):
    ins = ret[ret.index < HOLDOUT]
    oos = ret[ret.index >= HOLDOUT]
    return pe.metrics_from_returns(ins), pe.metrics_from_returns(oos), len(oos)


def main():
    sleeves = build_sleeves(allow_holdout=True)
    out = {}
    streams = {
        "capital_manager": run_capital_manager(sleeves, mode="mechanical")["returns"],
        "equal": pe.run_portfolio(sleeves, pe.allocator_equal)["returns"],
        "combo1": pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]},
                                   pe.allocator_equal)["returns"],
    }
    print(f"{'strategy':18s} | {'IS Sharpe/Calmar':>18s} | {'OOS Sharpe/Calmar/MaxDD':>26s}")
    for name, ret in streams.items():
        ins, oos, n = split(ret)
        out[name] = {"in_sample": ins, "out_of_sample": oos, "oos_days": n}
        print(f"{name:18s} | {ins['sharpe_ratio']:>7.2f} {ins['calmar_ratio']:>9.2f} | "
              f"{oos['sharpe_ratio']:>7.2f} {oos['calmar_ratio']:>8.2f} {oos['max_drawdown']:>9.1%}")
    oos_end = max(s.index.max() for s in streams.values())
    print(f"\nOOS window ends {oos_end.date()}")
    Path("results/capital_manager_oos.json").write_text(json.dumps(out, indent=2, default=str))
    print("Saved -> results/capital_manager_oos.json")


if __name__ == "__main__":
    main()
