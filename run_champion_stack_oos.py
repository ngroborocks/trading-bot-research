"""
run_champion_stack_oos.py — W4.3 SINGLE pre-registered OOS pass for the champion stack (v9).

Design LOCKED in paper/preregistration_s14.md (committed ff747fa, before this pass).
Runs the champion stack + comparators over the full continuous history, splits at
2024-01-01, reports IS vs OOS, then White's Reality Check (stationary block bootstrap)
of the champion stack vs the equal-weight 1/N benchmark on the OOS mean-return
differential. The champion stack is a SINGLE pre-registered config (not searched). Run
ONCE; no tweaking. F72.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from modules import portfolio_engine as pe
from modules import data_loader
from modules.agents.capital_manager_champions import champion_stack
from modules.agents.capital_manager import run_capital_manager
from run_capital_manager import build_sleeves

HOLDOUT = pd.Timestamp("2024-01-01")
N_BOOT, BLOCK = 2000, 21


def split(ret):
    return ret[ret.index < HOLDOUT], ret[ret.index >= HOLDOUT]


def stationary_idx(T, rng):
    out = []
    while len(out) < T:
        s = rng.randint(0, T); L = rng.geometric(1.0 / BLOCK)
        out.extend(range(s, min(s + L, T)))
    return np.array(out[:T])


def whites_rc(diff_df):
    T = len(diff_df)
    dbar = diff_df.mean()
    V = np.sqrt(T) * dbar.max()
    centered = (diff_df - diff_df.mean()).values
    rng = np.random.RandomState(14)
    Vstar = np.array([np.sqrt(T) * centered[stationary_idx(T, rng)].mean(axis=0).max() for _ in range(N_BOOT)])
    return float(V), float(np.mean(Vstar >= V)), dbar


def _bh(ticker):
    df = data_loader.load(ticker, include_holdout=True)
    return df["Close"].pct_change().fillna(0.0).rename(ticker)


def main():
    streams = {"champion_stack_v9": champion_stack(allow_holdout=True)}
    sleeves = build_sleeves(allow_holdout=True)
    streams["best_single_01a_GE"] = sleeves["01a_GE"]
    streams["equal_weight_1N"] = pe.run_portfolio(sleeves, pe.allocator_equal)["returns"]
    streams["combo1"] = pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]},
                                         pe.allocator_equal)["returns"]
    streams["capital_manager_v1"] = run_capital_manager(sleeves, mode="mechanical")["returns"]
    streams["buyhold_SPY"] = _bh("SPY")
    streams["buyhold_GE"] = _bh("GE")

    rows, oos_rets = {}, {}
    for name, ret in streams.items():
        ins, oos = split(ret)
        oos_rets[name] = oos
        rows[name] = {"is": pe.metrics_from_returns(ins), "oos": pe.metrics_from_returns(oos), "oos_days": len(oos)}

    print(f"{'config':24s} {'IS Shrp':>8s} {'OOS Shrp':>9s} {'OOS Clmr':>9s} {'OOS MaxDD':>10s}")
    for k, r in sorted(rows.items(), key=lambda kv: -kv[1]["oos"]["sharpe_ratio"]):
        print(f"{k:24s} {r['is']['sharpe_ratio']:>8.2f} {r['oos']['sharpe_ratio']:>9.2f} "
              f"{r['oos']['calmar_ratio']:>9.2f} {r['oos']['max_drawdown']:>10.1%}")

    # White's Reality Check: champion stack (single pre-registered config) vs equal-weight 1/N
    M = pd.DataFrame({"champion_stack_v9": oos_rets["champion_stack_v9"],
                      "equal_weight_1N": oos_rets["equal_weight_1N"]}).dropna(how="any")
    diff = M[["champion_stack_v9"]].sub(M["equal_weight_1N"], axis=0)
    V, p_rc, dbar = whites_rc(diff)

    eq_sh = rows["equal_weight_1N"]["oos"]["sharpe_ratio"]; cb_sh = rows["combo1"]["oos"]["sharpe_ratio"]
    cs_sh = rows["champion_stack_v9"]["oos"]["sharpe_ratio"]
    wins = bool(cs_sh > eq_sh and cs_sh > cb_sh and p_rc < 0.05)

    print(f"\nWhite's Reality Check: champion stack vs equal-weight 1/N (OOS, {len(M)} days):")
    print(f"  excess mean-return = {dbar['champion_stack_v9']*252*100:.2f}%/yr")
    print(f"  RC statistic V={V:.3f}, RC p-value={p_rc:.3f} -> "
          f"{'BEATS 1/N' if p_rc < 0.05 else 'does NOT beat 1/N (snooping-robust null)'}")
    print(f"  Win criterion (beat 1/N {eq_sh:.2f} AND combo1 {cb_sh:.2f} on OOS Sharpe AND RC p<0.05): "
          f"{'WIN' if wins else 'NO WIN'}  (champion stack OOS Sharpe {cs_sh:.2f})")

    Path("results/champion_stack_oos.json").write_text(json.dumps(rows, indent=2, default=str))
    Path("results/s14_reality_check.json").write_text(json.dumps(
        {"rc_statistic": V, "rc_pvalue": p_rc,
         "champion_stack_excess_meanret_annual": float(dbar["champion_stack_v9"] * 252),
         "champion_stack_oos_sharpe": cs_sh, "equal_weight_1N_oos_sharpe": eq_sh,
         "combo1_oos_sharpe": cb_sh, "win_criterion_met": wins,
         "oos_days": len(M), "n_configs": 1,
         "note": "Single pre-registered config (champion stack v9) vs 1/N benchmark; design locked in preregistration_s14.md before this pass."},
        indent=2))
    print("\nSaved -> results/champion_stack_oos.json, results/s14_reality_check.json")


if __name__ == "__main__":
    main()
