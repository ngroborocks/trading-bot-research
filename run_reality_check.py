"""
run_reality_check.py — W1.2: White's Reality Check (2000) data-snooping correction.

The project searched many (strategy x instrument x allocator) configs and selected
Combo 1 ex-post. This applies White's Reality Check to test whether the best observed
outperformance-over-buy&hold survives a correction for the number of strategies tried.

Method
------
1. Candidate set of (strategy, ticker) daily configs actually tried in the project.
   Each config's daily-return series and its MATCHED buy&hold daily-return series are
   produced by the SAME locked BacktestEngine (capital 100k, comm 0.001, slip 0.0005)
   on the same ticker/dates. Portfolio configs (Combo 1 allocators) use the
   portfolio_engine and are benchmarked against a 50/50 SPY+GE buy&hold portfolio.

2. Loss-differential per config:  d_k,t = strategy_ret_t - benchmark_ret_t
   (the risk-free term in "excess return" cancels). Performance measure = mean daily
   return, so f_k = mean_t d_k,t  (positive = beats buy&hold).

3. RC statistic:  V = max_k sqrt(n_k) * f_k.
   Null via the stationary bootstrap (Politis-Romano, mean block ~20, B=2000) of the
   RE-CENTERED differentials (d_k,t - f_k); each config resampled on its OWN index.
   For each bootstrap sample:  V* = max_k sqrt(n_k) * mean(resampled d_k).
   RC p-value = fraction of V* >= V.

4. Also reports each config's nominal one-sided p-value (no correction), and Combo 1
   equal-weight's nominal vs snooping-adjusted standing.

Output: results/multiple_comparison.json
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules import portfolio_engine as pe
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_01c_edgar_ml as m01c
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_02b_meanrev as m02b
from modules.strategies.long_term import module_02c_adx as m02c
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.long_term import module_04_tfidf as m04
from modules.strategies.long_term import module_09_expanded_news as m09

CAPITAL = 100_000
MEAN_BLOCK = 20          # stationary-bootstrap mean block length
B = 2000                 # bootstrap resamples
SEED = 12345


# ---------------------------------------------------------------------------
# Single-strategy daily returns via the locked engine (return series, indexed by date)
# ---------------------------------------------------------------------------

def strat_returns(make_fn, ticker, warmup, data_cache):
    data = data_cache[ticker]
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, make_fn(data), warmup_periods=warmup)
    eq = pd.Series(eng.equity_curve, index=data.index)
    return eq.pct_change().dropna()


def buyhold_returns(ticker, data_cache):
    """Buy&hold through the SAME engine (so the initial-trade costs match)."""
    data = data_cache[ticker]
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, lambda h, i: shares, warmup_periods=1)
    eq = pd.Series(eng.equity_curve, index=data.index)
    return eq.pct_change().dropna()


# ---------------------------------------------------------------------------
# Candidate config table:  (label, ticker, make_fn-or-None, warmup)
# make_fn None => buy&hold reference (not a candidate; used only to build benchmarks)
# ---------------------------------------------------------------------------

def build_single_configs():
    cfgs = []
    # 01a / 01c-i / 01c-ii / 01c-iii / 04 on AAPL, GE
    for tk in ["AAPL", "GE"]:
        cfgs.append((f"01a/{tk}",     tk, lambda d, t=tk: m01a.make_strategy(t, d, initial_capital=CAPITAL), 30))
        cfgs.append((f"01c-i/{tk}",   tk, lambda d, t=tk: m01c.make_strategy(t, d, scorer="finbert", initial_capital=CAPITAL), 30))
        cfgs.append((f"01c-ii/{tk}",  tk, lambda d, t=tk: m01c.make_strategy(t, d, scorer="distilbert", initial_capital=CAPITAL), 30))
        cfgs.append((f"01c-iii/{tk}", tk, lambda d, t=tk: m01c.make_strategy(t, d, scorer="claude", initial_capital=CAPITAL), 30))
        cfgs.append((f"04/{tk}",      tk, lambda d, t=tk: m04.make_strategy(t, d, initial_capital=CAPITAL), 30))
    # 02a / 02b / 02c on AAPL, GE, SPY
    for tk in ["AAPL", "GE", "SPY"]:
        cfgs.append((f"02a/{tk}", tk, lambda d, t=tk: m02a.make_strategy(t, d, initial_capital=CAPITAL), 252))
        cfgs.append((f"02b/{tk}", tk, lambda d, t=tk: m02b.make_strategy(t, d, initial_capital=CAPITAL), 20))
        cfgs.append((f"02c/{tk}", tk, lambda d, t=tk: m02c.make_strategy(t, d, initial_capital=CAPITAL), 28))
    # 03 (3-source) and 09 (4-source) on AAPL
    cfgs.append(("03_3src/AAPL", "AAPL", lambda d: m03.make_strategy("AAPL", d, sources=("edgar", "gdelt", "nyt"), initial_capital=CAPITAL), 30))
    cfgs.append(("09_4src/AAPL", "AAPL", lambda d: m09.make_strategy("AAPL", d, initial_capital=CAPITAL), 30))
    return cfgs


# ---------------------------------------------------------------------------
# Combo 1 portfolio configs vs a 50/50 SPY+GE buy&hold portfolio
# ---------------------------------------------------------------------------

def combo1_differentials(data_cache):
    """Return {label: d_series} for Combo 1 equal/risk_parity/kelly vs 50/50 SPY+GE B&H."""
    # Combo 1 sleeves (instrument-routed): 02a momentum on SPY + 01a EDGAR on GE.
    s_spy = strat_returns(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAPITAL), "SPY", 252, data_cache)
    s_ge  = strat_returns(lambda d: m01a.make_strategy("GE",  d, initial_capital=CAPITAL), "GE",  30,  data_cache)
    sleeves = {"02a_SPY_mom": s_spy, "01a_GE_edgar": s_ge}

    # 50/50 SPY+GE buy&hold benchmark portfolio (equal-weight, daily rebalanced) on the
    # SAME common dates the Combo 1 portfolio uses.
    bh_spy = buyhold_returns("SPY", data_cache)
    bh_ge  = buyhold_returns("GE",  data_cache)
    bench_df = pd.DataFrame({"SPY": bh_spy, "GE": bh_ge}).dropna(how="any")
    bench_ret = 0.5 * bench_df["SPY"] + 0.5 * bench_df["GE"]

    out = {}
    for alloc_name, alloc in pe.ALLOCATORS.items():
        res = pe.run_portfolio(sleeves, alloc)
        port_ret = res["returns"]
        common = port_ret.index.intersection(bench_ret.index)
        d = port_ret.loc[common] - bench_ret.loc[common]
        out[f"combo1_{alloc_name}"] = d
    return out


# ---------------------------------------------------------------------------
# Paired (strategy, benchmark) daily-return series per config — for the
# RISK-ADJUSTED Reality Check (Calmar / Sharpe are path functionals, so we
# cannot collapse to a per-bar differential; we must keep both paths aligned).
# ---------------------------------------------------------------------------

def build_paired_series(data_cache):
    """Return {label: (strat_ret_array, bench_ret_array)} aligned on common dates.

    Same 24 configs as the mean-return RC; the strategy/benchmark pairing is identical.
    """
    pairs = {}
    bh = {tk: buyhold_returns(tk, data_cache) for tk in data_cache}

    for label, tk, make_fn, warmup in build_single_configs():
        sr = strat_returns(make_fn, tk, warmup, data_cache)
        br = bh[tk]
        common = sr.index.intersection(br.index)
        pairs[label] = (sr.loc[common].to_numpy(), br.loc[common].to_numpy())

    # Combo 1: portfolio returns vs 50/50 SPY+GE buy&hold (same construction as diffs)
    s_spy = strat_returns(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAPITAL), "SPY", 252, data_cache)
    s_ge  = strat_returns(lambda d: m01a.make_strategy("GE",  d, initial_capital=CAPITAL), "GE",  30,  data_cache)
    sleeves = {"02a_SPY_mom": s_spy, "01a_GE_edgar": s_ge}
    bench_df = pd.DataFrame({"SPY": bh["SPY"], "GE": bh["GE"]}).dropna(how="any")
    bench_ret = 0.5 * bench_df["SPY"] + 0.5 * bench_df["GE"]
    for alloc_name, alloc in pe.ALLOCATORS.items():
        port_ret = pe.run_portfolio(sleeves, alloc)["returns"]
        common = port_ret.index.intersection(bench_ret.index)
        pairs[f"combo1_{alloc_name}"] = (port_ret.loc[common].to_numpy(),
                                         bench_ret.loc[common].to_numpy())
    return pairs


# ---------------------------------------------------------------------------
# Risk-adjusted performance metrics on a daily-return array (match the project's
# definitions in BacktestEngine.calculate_metrics / portfolio_engine).
# ---------------------------------------------------------------------------

RISK_FREE = 0.04


def _calmar(ret: np.ndarray) -> float:
    eq = np.cumprod(1.0 + ret)
    total = eq[-1] - 1.0
    n = len(eq)
    ann = (1.0 + total) ** (252.0 / n) - 1.0
    run_max = np.maximum.accumulate(eq)
    dd = (eq - run_max) / run_max
    max_dd = dd.min()
    if max_dd == 0:
        return np.nan
    return ann / abs(max_dd)


def _sharpe(ret: np.ndarray) -> float:
    excess = ret - RISK_FREE / 252.0
    sd = excess.std(ddof=0)
    if sd == 0:
        return 0.0
    return float(excess.mean() / sd * np.sqrt(252.0))


# ---------------------------------------------------------------------------
# Stationary bootstrap (Politis-Romano 1994)
# ---------------------------------------------------------------------------

def stationary_bootstrap_indices(n, mean_block, rng):
    """One stationary-bootstrap index sequence of length n (mean block = mean_block).

    Vectorised (Politis-Romano 1994): each position either starts a new block at a
    fresh uniform start (prob p = 1/mean_block) or continues the previous block
    (index+1, wrapping). Position 0 always starts a block.
    """
    p = 1.0 / mean_block
    new_block = rng.random(n) < p
    new_block[0] = True
    starts = rng.integers(0, n, size=n)          # candidate fresh starts
    # anchor[i] = the most recent block-start position <= i (forward-filled)
    pos = np.arange(n)
    anchor_pos = np.where(new_block, pos, -1)
    anchor_pos = np.maximum.accumulate(anchor_pos)
    offset = pos - anchor_pos                     # steps since the block started
    base = starts[anchor_pos]                     # the fresh start value of this block
    return (base + offset) % n


# ---------------------------------------------------------------------------
# Risk-adjusted Reality Check (studentized White RC on a scalar metric differential)
# ---------------------------------------------------------------------------

def risk_adjusted_rc(pairs, metric_fn, metric_name, rng):
    """White RC on f_k = metric(strat) - metric(benchmark), a full-sample scalar.

    For each config we resample the underlying daily returns with the stationary
    block bootstrap (same index draw applied to BOTH the strategy and its benchmark,
    preserving their joint dependence), recompute the metric differential per
    resample, and studentize by the bootstrap SE. The null max-statistic uses the
    RE-CENTERED bootstrap differentials (f*_b - f_k)/se_k.

        V        = max_k  f_k / se_k
        V*_b     = max_k (f*_{k,b} - f_k) / se_k
        RC p     = mean_b [ V*_b >= V ]
    """
    labels = list(pairs.keys())
    K = len(labels)
    n_k = np.array([len(pairs[l][0]) for l in labels])

    # observed differentials
    f_k = np.array([metric_fn(pairs[l][0]) - metric_fn(pairs[l][1]) for l in labels])

    # bootstrap differentials: B x K
    boot = np.empty((B, K))
    print(f"[RC-{metric_name}] stationary bootstrap: B={B}, mean_block={MEAN_BLOCK}, K={K} ...")
    for j, l in enumerate(labels):
        sr, br = pairs[l]
        n = n_k[j]
        for b in range(B):
            ix = stationary_bootstrap_indices(n, MEAN_BLOCK, rng)
            boot[b, j] = metric_fn(sr[ix]) - metric_fn(br[ix])
        if (j + 1) % 6 == 0 or j == K - 1:
            print(f"    {metric_name}: {j + 1}/{K} configs bootstrapped")

    se_k = boot.std(axis=0, ddof=1)
    se_k = np.where(se_k > 0, se_k, np.nan)

    # studentized observed statistics
    t_k = f_k / se_k
    V = float(np.nanmax(t_k))
    best_i = int(np.nanargmax(t_k))

    # per-config nominal one-sided p (H0: f_k <= 0) from the bootstrap t-distribution:
    # p = fraction of recentered bootstrap stats >= observed t_k
    recentered = (boot - f_k[None, :]) / se_k[None, :]      # B x K
    nominal_p = np.array([float((recentered[:, j] >= t_k[j]).mean()) for j in range(K)])

    # null max-statistic across configs (data-snooping correction)
    Vstar = np.nanmax(recentered, axis=1)                   # length B
    rc_p = float((Vstar >= V).mean())

    # Combo 1 equal-weight standing
    ci = labels.index("combo1_equal")
    combo1_rc_p = float((Vstar >= t_k[ci]).mean())

    per_config = []
    for j, l in enumerate(labels):
        per_config.append({
            "config": l,
            "n": int(n_k[j]),
            f"{metric_name}_strat": round(float(metric_fn(pairs[l][0])), 4),
            f"{metric_name}_bench": round(float(metric_fn(pairs[l][1])), 4),
            "f_diff": round(float(f_k[j]), 5),
            "se": round(float(se_k[j]), 5) if not np.isnan(se_k[j]) else None,
            "t_stat": round(float(t_k[j]), 4),
            "nominal_p_onesided": round(float(nominal_p[j]), 6),
            "beats_bench_in_sample": bool(f_k[j] > 0),
        })
    per_config.sort(key=lambda r: (r["t_stat"] if r["t_stat"] == r["t_stat"] else -1e9), reverse=True)

    return {
        "metric": metric_name,
        "n_configs": K,
        "best_config": labels[best_i],
        f"best_{metric_name}_diff": round(float(f_k[best_i]), 5),
        "best_t_stat_V": round(V, 4),
        "best_nominal_p": round(float(nominal_p[best_i]), 6),
        "RC_pvalue": round(rc_p, 6),
        "combo1_equal_diff": round(float(f_k[ci]), 5),
        "combo1_equal_strat": round(float(metric_fn(pairs['combo1_equal'][0])), 4),
        "combo1_equal_bench": round(float(metric_fn(pairs['combo1_equal'][1])), 4),
        "combo1_equal_nominal_p": round(float(nominal_p[ci]), 6),
        "combo1_equal_RC_adjusted_p": round(combo1_rc_p, 6),
        "n_configs_beating_bench_in_sample": int((f_k > 0).sum()),
        "n_configs_nominally_sig_5pct": int((nominal_p < 0.05).sum()),
        "any_beats_bench_after_correction_5pct": bool(rc_p < 0.05),
        "per_config": per_config,
    }


def run_risk_adjusted():
    """Build paired series and run the Calmar- and Sharpe-differential Reality Checks."""
    tickers = ["AAPL", "GE", "SPY"]
    data_cache = {tk: load(tk) for tk in tickers}

    print("[RC-riskadj] building paired (strategy, benchmark) return series ...")
    pairs = build_paired_series(data_cache)
    for l, (sr, br) in pairs.items():
        print(f"    {l:18s} n={len(sr):5d}  calmar {_calmar(sr):.3f} vs {_calmar(br):.3f}  "
              f"sharpe {_sharpe(sr):.3f} vs {_sharpe(br):.3f}")

    rng = np.random.default_rng(SEED)
    calmar_res = risk_adjusted_rc(pairs, _calmar, "calmar", rng)
    rng = np.random.default_rng(SEED)          # reset so Sharpe uses the same draws
    sharpe_res = risk_adjusted_rc(pairs, _sharpe, "sharpe", rng)

    out = {
        "method": ("Studentized White Reality Check (2000) on a full-sample risk-adjusted "
                   "metric differential vs matched buy&hold; stationary block bootstrap "
                   "(Politis-Romano 1994) of the underlying daily returns (same index draw "
                   "applied to strategy and benchmark)."),
        "engine": {"initial_capital": CAPITAL, "commission": 0.001, "slippage": 0.0005},
        "bootstrap": {"B": B, "mean_block_length": MEAN_BLOCK, "seed": SEED},
        "calmar_differential": calmar_res,
        "sharpe_differential": sharpe_res,
    }
    Path("results").mkdir(exist_ok=True)
    outpath = Path("results/multiple_comparison_riskadj.json")
    outpath.write_text(json.dumps(out, indent=2))
    print(f"\nSaved -> {outpath}")

    for res in (calmar_res, sharpe_res):
        m = res["metric"]
        print("\n" + "=" * 70)
        print(f"Risk-adjusted Reality Check — {m.upper()} differential")
        print("=" * 70)
        print(f"configs tested              : {res['n_configs']}")
        print(f"best config                 : {res['best_config']}")
        print(f"  best {m} diff            : {res[f'best_{m}_diff']}")
        print(f"  best studentized V        : {res['best_t_stat_V']}")
        print(f"  best nominal one-sided p  : {res['best_nominal_p']:.4f}")
        print(f"  RC (snooping-adj) p-value : {res['RC_pvalue']:.4f}")
        print(f"configs beating bench (IS)  : {res['n_configs_beating_bench_in_sample']} / {res['n_configs']}")
        print(f"nominally sig at 5%         : {res['n_configs_nominally_sig_5pct']} / {res['n_configs']}")
        print(f"ANY beats bench after RC@5% : {res['any_beats_bench_after_correction_5pct']}")
        print(f"Combo1 equal {m}: strat {res['combo1_equal_strat']} vs bench {res['combo1_equal_bench']} "
              f"(diff {res['combo1_equal_diff']})")
        print(f"Combo1 equal nominal p      : {res['combo1_equal_nominal_p']:.4f}")
        print(f"Combo1 equal RC-adjusted p  : {res['combo1_equal_RC_adjusted_p']:.4f}")
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    rng = np.random.default_rng(SEED)

    tickers = ["AAPL", "GE", "SPY"]
    data_cache = {tk: load(tk) for tk in tickers}

    # ---- build per-config loss-differential series d_k = strat_ret - bench_ret ----
    diffs = {}            # label -> d series (own index)

    print("[RC] building single-strategy configs ...")
    bh_cache = {tk: buyhold_returns(tk, data_cache) for tk in tickers}
    for label, tk, make_fn, warmup in build_single_configs():
        sr = strat_returns(make_fn, tk, warmup, data_cache)
        br = bh_cache[tk]
        common = sr.index.intersection(br.index)
        d = sr.loc[common] - br.loc[common]
        diffs[label] = d
        print(f"    {label:16s} n={len(d):5d}  f=mean_d={d.mean(): .3e}")

    print("[RC] building Combo 1 portfolio configs ...")
    for label, d in combo1_differentials(data_cache).items():
        diffs[label] = d
        print(f"    {label:16s} n={len(d):5d}  f=mean_d={d.mean(): .3e}")

    labels = list(diffs.keys())
    K = len(labels)

    # ---- observed statistics ----
    n_k = np.array([len(diffs[l]) for l in labels])
    f_k = np.array([float(diffs[l].mean()) for l in labels])
    sqrt_n = np.sqrt(n_k)
    stat_k = sqrt_n * f_k                       # sqrt(n_k) * f_k
    V = float(stat_k.max())
    best_i = int(np.argmax(stat_k))
    best_label = labels[best_i]

    # ---- per-config nominal one-sided p-value (H0: f_k <= 0) ----
    # studentised: t_k = sqrt(n_k) * f_k / std(d_k); one-sided normal upper tail.
    from math import erfc, sqrt
    sd_k = np.array([float(diffs[l].std(ddof=1)) for l in labels])
    t_k = np.where(sd_k > 0, sqrt_n * f_k / sd_k, 0.0)
    nominal_p = np.array([0.5 * erfc(t / sqrt(2.0)) for t in t_k])   # P(Z >= t)

    # ---- stationary-bootstrap null for V (recentered differentials) ----
    # Precompute numpy arrays of the recentered series d_k - f_k.
    arrs = [diffs[l].to_numpy() - f_k[j] for j, l in enumerate(labels)]

    print(f"[RC] stationary bootstrap: B={B}, mean_block={MEAN_BLOCK}, K={K} configs ...")
    Vstar = np.empty(B)
    for b in range(B):
        best = -np.inf
        for j in range(K):
            n = n_k[j]
            ix = stationary_bootstrap_indices(n, MEAN_BLOCK, rng)
            m = arrs[j][ix].mean()
            val = sqrt_n[j] * m
            if val > best:
                best = val
        Vstar[b] = best
        if (b + 1) % 500 == 0:
            print(f"    bootstrap {b + 1}/{B}")

    rc_p = float((Vstar >= V).mean())

    # ---- Combo 1 equal-weight standing ----
    combo1_eq_label = "combo1_equal"
    ci = labels.index(combo1_eq_label)
    combo1_nominal_p = float(nominal_p[ci])
    # snooping-adjusted p-value for Combo 1 equal: P(max_k V* >= its own statistic)
    combo1_stat = float(stat_k[ci])
    combo1_rc_p = float((Vstar >= combo1_stat).mean())

    # ---- assemble per-config table ----
    per_config = []
    for j, l in enumerate(labels):
        per_config.append({
            "config": l,
            "n": int(n_k[j]),
            "f_mean_daily_diff": round(f_k[j], 8),
            "sqrt_n_f": round(float(stat_k[j]), 6),
            "t_stat": round(float(t_k[j]), 4),
            "nominal_p_onesided": round(float(nominal_p[j]), 6),
            "beats_bh_in_sample": bool(f_k[j] > 0),
        })
    per_config.sort(key=lambda r: r["sqrt_n_f"], reverse=True)

    out = {
        "method": "White's Reality Check (2000), stationary bootstrap (Politis-Romano 1994)",
        "engine": {"initial_capital": CAPITAL, "commission": 0.001, "slippage": 0.0005},
        "performance_measure": "mean daily return differential vs matched buy&hold",
        "bootstrap": {"B": B, "mean_block_length": MEAN_BLOCK, "seed": SEED},
        "n_configs": K,
        "best_config": best_label,
        "best_f": round(float(f_k[best_i]), 8),
        "best_sqrt_n_f_V": round(V, 6),
        "best_nominal_p": round(float(nominal_p[best_i]), 6),
        "RC_pvalue": round(rc_p, 6),
        "combo1_equal_nominal_p": round(combo1_nominal_p, 6),
        "combo1_equal_RC_adjusted_p": round(combo1_rc_p, 6),
        "combo1_equal_f": round(float(f_k[ci]), 8),
        "n_configs_beating_bh_in_sample": int((f_k > 0).sum()),
        "n_configs_nominally_sig_5pct": int((nominal_p < 0.05).sum()),
        "any_beats_bh_after_correction_5pct": bool(rc_p < 0.05),
        "per_config": per_config,
    }

    Path("results").mkdir(exist_ok=True)
    outpath = Path("results/multiple_comparison.json")
    outpath.write_text(json.dumps(out, indent=2))
    print(f"\nSaved -> {outpath}")

    # ---- console summary ----
    print("\n" + "=" * 70)
    print("White's Reality Check — summary")
    print("=" * 70)
    print(f"configs tested              : {K}")
    print(f"best config                 : {best_label}")
    print(f"  best f (mean daily diff)  : {f_k[best_i]: .3e}  (annualised ~ {f_k[best_i]*252: .2%})")
    print(f"  best nominal one-sided p  : {nominal_p[best_i]:.4f}")
    print(f"  RC (snooping-adj) p-value : {rc_p:.4f}")
    print(f"configs beating B&H in-samp : {(f_k > 0).sum()} / {K}")
    print(f"nominally sig at 5%         : {(nominal_p < 0.05).sum()} / {K}")
    print(f"ANY beats B&H after RC@5%   : {rc_p < 0.05}")
    print(f"Combo1 equal nominal p      : {combo1_nominal_p:.4f}")
    print(f"Combo1 equal RC-adjusted p  : {combo1_rc_p:.4f}")


if __name__ == "__main__":
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("all", "mean"):
        main()
    if mode in ("all", "riskadj"):
        run_risk_adjusted()
