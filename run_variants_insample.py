"""
run_variants_insample.py — in-sample (pre-2024) metrics for all WS4 variants (F62-68).
NO hold-out touched here. OOS is a separate, single-pass script run after this commits.
"""
import json
from pathlib import Path

from modules import portfolio_engine as pe
from modules.agents.capital_manager_variants import VARIANTS
from modules.agents.capital_manager import run_capital_manager
from run_capital_manager import build_sleeves


def main():
    out = {}
    # variants
    for name, fn in VARIANTS.items():
        try:
            ret = fn(False)
            out[name] = {**pe.metrics_from_returns(ret), "n_days": len(ret),
                         "start": str(ret.index[0].date()), "end": str(ret.index[-1].date())}
        except Exception as e:
            out[name] = {"error": str(e)[:120]}
    # baselines for context
    sleeves = build_sleeves(allow_holdout=False)
    out["equal_weight"] = pe.run_portfolio(sleeves, pe.allocator_equal)["metrics"]
    out["v1_capital_manager"] = run_capital_manager(sleeves, mode="mechanical")["metrics"]
    out["combo1"] = pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]},
                                     pe.allocator_equal)["metrics"]

    print(f"{'variant':26s} {'Sharpe':>7s} {'Calmar':>7s} {'MaxDD':>8s} {'TotRet':>9s}")
    for k, m in out.items():
        if "error" in m:
            print(f"{k:26s}  ERROR: {m['error']}"); continue
        print(f"{k:26s} {m['sharpe_ratio']:>7.2f} {m['calmar_ratio']:>7.2f} "
              f"{m['max_drawdown']:>8.1%} {m['total_return']:>9.1%}")
    Path("results/capital_manager_variants_insample.json").write_text(json.dumps(out, indent=2, default=str))
    print("\nSaved -> results/capital_manager_variants_insample.json")


if __name__ == "__main__":
    main()
