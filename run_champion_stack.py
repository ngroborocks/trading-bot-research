"""
run_champion_stack.py — W4.2 in-sample backtest of the champion stack (v9) vs baselines.

Design locked in paper/preregistration_s14.md. In-sample = pre-2024. Compares the
champion stack against: best single champion (01a_GE), equal-weight all-8-sleeve 1/N,
Combo 1, and capital_manager v1. OOS is a SEPARATE single pass (run_champion_stack_oos.py).
"""
import json
from pathlib import Path

from modules import portfolio_engine as pe
from modules.agents.capital_manager_champions import champion_stack, CHAMPION_SLEEVES, DD_X, VOL_TARGET
from modules.agents.capital_manager import run_capital_manager
from run_capital_manager import build_sleeves


def _row(name, m):
    return (f"  {name:24s} ret={m['total_return']:>9.1%}  sharpe={m['sharpe_ratio']:>5.2f}  "
            f"maxDD={m['max_drawdown']:>7.1%}  calmar={m['calmar_ratio']:>5.2f}")


def main():
    out = {"_design": {"sleeves": CHAMPION_SLEEVES, "dd_x": DD_X, "vol_target": VOL_TARGET,
                       "preregistration": "paper/preregistration_s14.md"}}

    cs = champion_stack(allow_holdout=False)
    out["champion_stack_v9"] = pe.metrics_from_returns(cs)

    sleeves = build_sleeves(allow_holdout=False)
    out["best_single_01a_GE"] = pe.metrics_from_returns(sleeves["01a_GE"])
    out["equal_weight_1N_8sleeve"] = pe.run_portfolio(sleeves, pe.allocator_equal)["metrics"]
    out["combo1"] = pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]},
                                     pe.allocator_equal)["metrics"]
    out["capital_manager_v1"] = run_capital_manager(sleeves, mode="mechanical")["metrics"]

    print("Champion stack (v9) in-sample vs baselines (pre-2024):")
    for k in ["champion_stack_v9", "best_single_01a_GE", "equal_weight_1N_8sleeve", "combo1", "capital_manager_v1"]:
        print(_row(k, out[k]))

    Path("results/champion_stack_insample.json").write_text(json.dumps(out, indent=2, default=str))
    print("\nSaved -> results/champion_stack_insample.json")


if __name__ == "__main__":
    main()
