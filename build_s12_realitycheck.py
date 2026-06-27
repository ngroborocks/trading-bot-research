"""
build_s12_realitycheck.py — W7 rigor: is the one in-sample "winner" of Session 12
(sector rotation, module_26) snooping-robust? Recompute its daily return stream and
stationary-block-bootstrap the Sharpe differential vs SPY, then apply the
multiple-comparison adjustment for the ~configs searched this session.

The capital manager (the other in-sample positive) is NOT re-tested here — it already
failed directly out-of-sample (F52), which is a stronger refutation than a p-value.
"""
import json
import numpy as np
import pandas as pd
from modules import data_loader

RF = 0.04
SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLU", "XLB", "XLI", "XLRE", "XLC"]
N_CONFIGS = 49   # ~24 (S11) + ~25 (S12 module-level configs); conservative lower bound
N_BOOT = 2000
BLOCK = 21


def load_close(t):
    df = data_loader.load(t)
    return df["Close"].rename(t)


def sector_rotation_returns():
    px = pd.concat([load_close(t) for t in SECTORS], axis=1).sort_index()
    rets = px.pct_change()
    mom = px.pct_change(63)
    month_ends = px.resample("ME").last().index
    w = pd.DataFrame(0.0, index=px.index, columns=SECTORS)
    for dt in month_ends:
        hist = mom.loc[mom.index <= dt].iloc[-1] if len(mom.loc[mom.index <= dt]) else None
        if hist is None:
            continue
        top = hist.dropna().nlargest(3).index
        if len(top):
            w.loc[px.index > dt, :] = 0.0
            w.loc[px.index > dt, top] = 1.0 / len(top)
    w = w.shift(1).fillna(0.0)
    turn = w.diff().abs().sum(axis=1)
    port = (w * rets).sum(axis=1) - 0.0015 * turn
    return port.dropna()


def sharpe(r):
    e = r - RF / 252
    return float(e.mean() / e.std() * np.sqrt(252)) if e.std() > 0 else 0.0


def main():
    rot = sector_rotation_returns()
    spy = load_close("SPY").pct_change().reindex(rot.index).dropna()
    rot = rot.reindex(spy.index).dropna()
    diff = (rot - spy).dropna()
    obs = sharpe(rot) - sharpe(spy)

    # stationary block bootstrap of the Sharpe differential under H0 (demeaned)
    x = (diff - diff.mean()).values
    n = len(x)
    rng = np.random.RandomState(12345)
    boot = np.empty(N_BOOT)
    for b in range(N_BOOT):
        idx, out = [], []
        while len(out) < n:
            start = rng.randint(0, n)
            L = rng.geometric(1.0 / BLOCK)
            out.extend(range(start, min(start + L, n)))
        s = np.array(out[:n])
        bs = x[s]
        e = bs - RF / 252
        boot[b] = e.mean() / e.std() * np.sqrt(252) if e.std() > 0 else 0.0
    p_nominal = float(np.mean(np.abs(boot) >= abs(obs)))
    p_bonf = min(1.0, p_nominal * N_CONFIGS)

    out = {"strategy": "module_26 sector rotation vs SPY",
           "sharpe_rotation": round(sharpe(rot), 4), "sharpe_spy": round(sharpe(spy), 4),
           "sharpe_diff": round(obs, 4), "n_days": n,
           "p_nominal_bootstrap": round(p_nominal, 4),
           "n_configs_searched": N_CONFIGS, "p_bonferroni_adjusted": round(p_bonf, 4),
           "snooping_robust": bool(p_bonf < 0.05)}
    print(json.dumps(out, indent=2))
    import pathlib; pathlib.Path("results/s12_reality_check.json").write_text(json.dumps(out, indent=2))
    print("Saved -> results/s12_reality_check.json")


if __name__ == "__main__":
    main()
