"""
run_variants_oos.py — SINGLE pre-registered OOS pass for WS4 (F69/F70).

Runs each variant + v1 + equal-weight + Combo 1 over the full continuous history,
splits at 2024-01-01, reports IS vs OOS, then White's Reality Check (stationary
block bootstrap) of every config vs the equal-weight benchmark on OOS mean-return
differential — answering "does ANY config beat 1/N after correcting for the search?"

Designs are LOCKED (preregistration_s13.md, committed d63ad2b). Run once; no tweaking.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from modules import portfolio_engine as pe
from modules.agents.capital_manager_variants import VARIANTS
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
    """diff_df: OOS daily (config - benchmark) returns, columns=configs. Returns (V, p, means)."""
    T = len(diff_df)
    dbar = diff_df.mean()
    V = np.sqrt(T) * dbar.max()
    centered = (diff_df - diff_df.mean()).values
    rng = np.random.RandomState(13)
    Vstar = np.array([np.sqrt(T) * centered[stationary_idx(T, rng)].mean(axis=0).max() for _ in range(N_BOOT)])
    return float(V), float(np.mean(Vstar >= V)), dbar


def main():
    streams = {}
    for name, fn in VARIANTS.items():
        try:
            streams[name] = fn(True)
        except Exception as e:
            print(f"  {name}: skipped ({str(e)[:50]})")
    sleeves = build_sleeves(allow_holdout=True)
    streams["v1_capital_manager"] = run_capital_manager(sleeves, mode="mechanical")["returns"]
    streams["equal_weight"] = pe.run_portfolio(sleeves, pe.allocator_equal)["returns"]
    streams["combo1"] = pe.run_portfolio({"02a_SPY": sleeves["02a_SPY"], "01a_GE": sleeves["01a_GE"]},
                                         pe.allocator_equal)["returns"]

    rows, oos_rets = {}, {}
    for name, ret in streams.items():
        ins, oos = split(ret)
        oos_rets[name] = oos
        rows[name] = {"is": pe.metrics_from_returns(ins), "oos": pe.metrics_from_returns(oos),
                      "oos_days": len(oos)}

    print(f"{'config':26s} {'IS Shrp':>8s} {'OOS Shrp':>9s} {'OOS Clmr':>9s} {'OOS MaxDD':>10s}")
    for k, r in sorted(rows.items(), key=lambda kv: -kv[1]["oos"]["sharpe_ratio"]):
        print(f"{k:26s} {r['is']['sharpe_ratio']:>8.2f} {r['oos']['sharpe_ratio']:>9.2f} "
              f"{r['oos']['calmar_ratio']:>9.2f} {r['oos']['max_drawdown']:>10.1%}")

    # White's Reality Check vs equal-weight (configs = everything except the benchmark + combo1)
    bench = oos_rets["equal_weight"]
    configs = [k for k in oos_rets if k not in ("equal_weight", "combo1")]
    M = pd.DataFrame({k: oos_rets[k] for k in configs + ["equal_weight"]}).dropna(how="any")
    diff = M[configs].sub(M["equal_weight"], axis=0)
    V, p_rc, dbar = whites_rc(diff)
    eq_sh = rows["equal_weight"]["oos"]["sharpe_ratio"]; cb_sh = rows["combo1"]["oos"]["sharpe_ratio"]
    winners = [k for k in configs
               if rows[k]["oos"]["sharpe_ratio"] > eq_sh and rows[k]["oos"]["sharpe_ratio"] > cb_sh]

    print(f"\nWhite's Reality Check vs equal-weight (OOS, {len(M)} days, {len(configs)} configs):")
    print(f"  best mean-return config: {dbar.idxmax()} (excess={dbar.max()*252*100:.2f}%/yr)")
    print(f"  RC statistic V={V:.3f}, RC p-value={p_rc:.3f}  -> "
          f"{'a config beats 1/N' if p_rc < 0.05 else 'NO config beats 1/N (snooping-robust null)'}")
    print(f"  beat BOTH equal({eq_sh:.2f}) AND combo1({cb_sh:.2f}) on OOS Sharpe: {winners or 'NONE'}")

    Path("results/capital_manager_variants_oos.json").write_text(json.dumps(rows, indent=2, default=str))
    Path("results/s13_reality_check.json").write_text(json.dumps(
        {"rc_statistic": V, "rc_pvalue": p_rc, "best_meanret_config": dbar.idxmax(),
         "best_meanret_excess_annual": float(dbar.max() * 252),
         "oos_sharpe_winners_vs_equal_and_combo1": winners,
         "oos_days": len(M), "n_configs": len(configs)}, indent=2))
    print("\nSaved -> results/capital_manager_variants_oos.json, results/s13_reality_check.json")


if __name__ == "__main__":
    main()
