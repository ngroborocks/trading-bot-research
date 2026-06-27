"""
run_capital_manager.py — backtest the capital manager vs baselines (W6.4 / F51).

Signal universe = the 8 daily strategies that produce usable return streams
(01a/02a/04/03/09). Intraday + alt-data modules are excluded (cost-killed / blocked
/ null — they carry no usable historical signal; documented in Finding 51).
Baselines: equal-weight, risk-parity, Kelly (over the same 8 sleeves), best single
strategy (01a-GE), and Combo 1 (02a-SPY + 01a-GE equal-weight).
"""

import json
from pathlib import Path

from modules import portfolio_engine as pe
from modules.agents.capital_manager import run_capital_manager
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_04_tfidf as m04
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.long_term import module_09_expanded_news as m09

CAP = 100_000


def build_sleeves(allow_holdout=False):
    specs = {
        "01a_GE":   (lambda d: m01a.make_strategy("GE", d, initial_capital=CAP), "GE", 30),
        "01a_AAPL": (lambda d: m01a.make_strategy("AAPL", d, initial_capital=CAP), "AAPL", 30),
        "02a_SPY":  (lambda d: m02a.make_strategy("SPY", d, initial_capital=CAP), "SPY", 252),
        "02a_GE":   (lambda d: m02a.make_strategy("GE", d, initial_capital=CAP), "GE", 252),
        "02a_AAPL": (lambda d: m02a.make_strategy("AAPL", d, initial_capital=CAP), "AAPL", 252),
        "04_GE":    (lambda d: m04.make_strategy("GE", d, initial_capital=CAP), "GE", 30),
        "03_AAPL":  (lambda d: m03.make_strategy("AAPL", d, sources=("edgar", "gdelt", "nyt"), initial_capital=CAP), "AAPL", 30),
        "09_AAPL":  (lambda d: m09.make_strategy("AAPL", d, initial_capital=CAP), "AAPL", 30),
    }
    out = {}
    for name, (fac, tk, wu) in specs.items():
        r, _ = pe.sleeve_returns(fac, tk, warmup=wu, allow_holdout=allow_holdout)
        out[name] = r
    return out


def _row(name, m):
    return (f"  {name:18s} ret={m['total_return']:>9.1%}  sharpe={m['sharpe_ratio']:>5.2f}  "
            f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>5.2f}")


def main():
    sleeves = build_sleeves(allow_holdout=False)
    out = {}

    cm = run_capital_manager(sleeves, mode="mechanical")
    out["capital_manager_mech"] = {**cm["metrics"], "avg_exposure": cm["avg_exposure"],
                                   "window": f"{cm['start']}..{cm['end']}", "n_days": cm["n_days"]}
    print("Capital manager (mechanical) + baselines, window", cm["start"], "..", cm["end"])
    print(_row("capital_manager", cm["metrics"]))

    for alloc_name, alloc in pe.ALLOCATORS.items():
        res = pe.run_portfolio(sleeves, alloc)
        out[alloc_name] = res["metrics"]
        print(_row(alloc_name, res["metrics"]))

    # references
    out["01a_GE_solo"] = pe.metrics_from_returns(sleeves["01a_GE"])
    print(_row("01a_GE (best single)", out["01a_GE_solo"]))
    combo1 = pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]}, pe.allocator_equal)
    out["combo1"] = combo1["metrics"]
    print(_row("combo1 (02a+01a)", combo1["metrics"]))

    Path("results/capital_manager.json").write_text(json.dumps(out, indent=2, default=str))
    print("\nSaved -> results/capital_manager.json")


if __name__ == "__main__":
    main()
