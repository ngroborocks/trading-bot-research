"""
run_random_signal_control.py — W1.4 random-signal Monte-Carlo control.

Question: is module_01a-GE's drawdown reduction (buy&hold -85.5% -> 01a -57.1%)
distinguishable from a RANDOM long/flat signal matched to 01a's trading
frequency, or could random timing achieve the same?

Method:
  1. Re-run 01a on full GE history; record its exact per-bar position path
     (the strategy's target series) and its metrics.
  2. Build a NULL distribution of max_drawdown from 1000 random long/flat
     signals matched to 01a's behaviour:
       - PRIMARY: block-permutation of 01a's own position series (block ~20)
         -> preserves invested-fraction AND switch count AND persistence.
       - SECONDARY: iid Bernoulli at the empirical invested rate.
  3. Backtest every random signal through the SAME engine (100k, 0.001, 0.0005,
     warmup 30) and collect max_drawdown / total_return / sharpe.
  4. p-value = fraction of random signals with max_drawdown <= 01a's -57.1%
     (as good or better). Report 01a's percentile in the null.
  5. Agent baseline: GE 2015-2023, 200 random long/flat signals matched to the
     01a_edgar reference trade count -> null Sharpe distribution vs reference.

No look-ahead concern: random signals are pre-computed full paths, but the
engine still only ever calls strategy(history, i) with data[:i+1], and each
random path is a fixed 0/full array indexed by bar, so position[i] depends only
on i (decided before the run). This is a control experiment, not a tradeable
strategy, so "knowing the whole path in advance" is exactly the point.

Outputs:
  results/random_signal_control.json
  charts/random_signal/null_distribution_drawdown.png
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.news_loader import _load_cache
from modules.strategies.long_term.module_01a_edgar_algo import make_strategy, _build_signal_table

CAP = 100_000
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 30
TICKER = "GE"
N_SIM = 1000
BLOCK = 20
SEED = 20240624

ACTUAL_DD = -0.5713  # 01a-GE full max_drawdown (from ablation_01a_GE.json), reconfirmed below


def make_path_strategy(positions: np.ndarray):
    """Strategy that returns the pre-computed target position for bar idx."""
    def strat(history, idx):
        return int(positions[idx])
    return strat


def backtest_positions(data, positions):
    eng = BacktestEngine(initial_capital=CAP, commission=COMMISSION, slippage=SLIPPAGE)
    eng.run(data, make_path_strategy(positions), warmup_periods=WARMUP)
    return eng.calculate_metrics()


def record_01a_path(data):
    """Run 01a once, record its realized target position at every bar."""
    strat = make_strategy(TICKER, data, initial_capital=CAP)
    positions = np.zeros(len(data), dtype=np.int64)
    for i in range(len(data)):
        if i < WARMUP:
            positions[i] = 0
            continue
        positions[i] = int(strat(data.iloc[: i + 1], i))
    # verify via a clean backtest of the recorded path
    metrics = backtest_positions(data, positions)
    return positions, metrics


def block_permute(positions, block, rng):
    """Block-permutation: chop the position path into contiguous blocks of
    length `block` and shuffle block order. Preserves invested fraction,
    persistence, and (approximately) switch count."""
    n = len(positions)
    blocks = [positions[i:i + block] for i in range(0, n, block)]
    order = rng.permutation(len(blocks))
    out = np.concatenate([blocks[k] for k in order])
    return out[:n]


def bernoulli_path(full_pos, invested_frac, n, warmup, rng):
    """iid Bernoulli long/flat at the matched invested rate."""
    draws = rng.random(n) < invested_frac
    out = np.where(draws, full_pos, 0).astype(np.int64)
    out[:warmup] = 0
    return out


def count_switches(positions):
    return int((np.diff(positions) != 0).sum())


def summarize(arr):
    a = np.asarray(arr, dtype=float)
    return {
        "n": int(len(a)),
        "mean": float(np.mean(a)),
        "median": float(np.median(a)),
        "std": float(np.std(a, ddof=1)),
        "min": float(np.min(a)),
        "max": float(np.max(a)),
        "p01": float(np.percentile(a, 1)),
        "p05": float(np.percentile(a, 5)),
        "p10": float(np.percentile(a, 10)),
        "p25": float(np.percentile(a, 25)),
        "p50": float(np.percentile(a, 50)),
        "p75": float(np.percentile(a, 75)),
        "p90": float(np.percentile(a, 90)),
        "p95": float(np.percentile(a, 95)),
        "p99": float(np.percentile(a, 99)),
    }


def percentile_of(value, arr):
    """Percentile rank of `value` within `arr` (fraction of arr <= value)."""
    a = np.asarray(arr, dtype=float)
    return float((a <= value).mean() * 100.0)


def run_full_history_control():
    data = load(TICKER)
    n = len(data)
    full_pos = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))

    # buy & hold reference on identical engine
    bh_metrics = backtest_positions(data, np.full(n, full_pos, dtype=np.int64))

    # 01a realized path + metrics
    positions, m01a = record_01a_path(data)
    invested_frac = float((positions > 0).mean())
    invested_frac_post_warmup = float((positions[WARMUP:] > 0).mean())
    n_switches_01a = count_switches(positions)
    actual_dd = float(m01a["max_drawdown"])
    print(f"[full-history] GE {n} bars | 01a maxDD={actual_dd:.4f} "
          f"trades={m01a['num_trades']} switches={n_switches_01a} "
          f"invested_frac={invested_frac:.4f} (post-warmup {invested_frac_post_warmup:.4f})")
    print(f"[full-history] buy&hold maxDD={bh_metrics['max_drawdown']:.4f} "
          f"ret={bh_metrics['total_return']:.2f}")

    rng = np.random.default_rng(SEED)

    # PRIMARY: block-permutation
    bp_dd, bp_ret, bp_sharpe, bp_sw = [], [], [], []
    for _ in range(N_SIM):
        p = block_permute(positions, BLOCK, rng)
        m = backtest_positions(data, p)
        bp_dd.append(m["max_drawdown"]); bp_ret.append(m["total_return"])
        bp_sharpe.append(m["sharpe_ratio"]); bp_sw.append(count_switches(p))

    # SECONDARY: iid Bernoulli at matched invested rate
    be_dd, be_ret, be_sharpe, be_sw = [], [], [], []
    for _ in range(N_SIM):
        p = bernoulli_path(full_pos, invested_frac_post_warmup, n, WARMUP, rng)
        m = backtest_positions(data, p)
        be_dd.append(m["max_drawdown"]); be_ret.append(m["total_return"])
        be_sharpe.append(m["sharpe_ratio"]); be_sw.append(count_switches(p))

    bp_dd = np.array(bp_dd); be_dd = np.array(be_dd)

    # p-value: fraction of random signals AS GOOD OR BETTER (dd <= actual_dd)
    bp_pval = float((bp_dd <= actual_dd).mean())
    be_pval = float((be_dd <= actual_dd).mean())
    # percentile of actual in null (low percentile = actual is among the best/lowest dd)
    bp_pct = percentile_of(actual_dd, bp_dd)
    be_pct = percentile_of(actual_dd, be_dd)

    print(f"[block-perm]  maxDD null mean={bp_dd.mean():.4f} median={np.median(bp_dd):.4f} "
          f"| 01a pct={bp_pct:.1f} p={bp_pval:.4f} | mean switches={np.mean(bp_sw):.0f}")
    print(f"[bernoulli]   maxDD null mean={be_dd.mean():.4f} median={np.median(be_dd):.4f} "
          f"| 01a pct={be_pct:.1f} p={be_pval:.4f} | mean switches={np.mean(be_sw):.0f}")

    result = {
        "window": f"{data.index[0].date()}..{data.index[-1].date()}",
        "n_bars": n,
        "n_sim": N_SIM,
        "block_length": BLOCK,
        "engine": {"capital": CAP, "commission": COMMISSION, "slippage": SLIPPAGE, "warmup": WARMUP},
        "actual_01a": {
            "max_drawdown": actual_dd,
            "total_return": float(m01a["total_return"]),
            "sharpe_ratio": float(m01a["sharpe_ratio"]),
            "num_trades": int(m01a["num_trades"]),
            "n_switches": n_switches_01a,
            "invested_frac": invested_frac,
            "invested_frac_post_warmup": invested_frac_post_warmup,
        },
        "buy_hold": {
            "max_drawdown": float(bh_metrics["max_drawdown"]),
            "total_return": float(bh_metrics["total_return"]),
            "sharpe_ratio": float(bh_metrics["sharpe_ratio"]),
        },
        "block_permutation": {
            "max_drawdown": summarize(bp_dd),
            "total_return": summarize(bp_ret),
            "sharpe_ratio": summarize(bp_sharpe),
            "mean_switches": float(np.mean(bp_sw)),
            "actual_percentile": bp_pct,
            "p_value_as_good_or_better": bp_pval,
        },
        "iid_bernoulli": {
            "max_drawdown": summarize(be_dd),
            "total_return": summarize(be_ret),
            "sharpe_ratio": summarize(be_sharpe),
            "mean_switches": float(np.mean(be_sw)),
            "actual_percentile": be_pct,
            "p_value_as_good_or_better": be_pval,
        },
    }

    # chart
    Path("charts/random_signal").mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.hist(bp_dd * 100, bins=40, alpha=0.6, color="steelblue",
            label=f"Block-permutation null (n={N_SIM})", edgecolor="white", linewidth=0.3)
    ax.hist(be_dd * 100, bins=40, alpha=0.45, color="darkorange",
            label=f"iid-Bernoulli null (n={N_SIM})", edgecolor="white", linewidth=0.3)
    ax.axvline(actual_dd * 100, color="crimson", linewidth=2.2,
               label=f"01a actual = {actual_dd*100:.1f}%")
    ax.axvline(bh_metrics["max_drawdown"] * 100, color="black", linestyle="--", linewidth=1.5,
               label=f"buy & hold = {bh_metrics['max_drawdown']*100:.1f}%")
    ax.set_xlabel("Max drawdown (%)")
    ax.set_ylabel("Frequency")
    ax.set_title(f"GE {result['window']} — null distribution of max drawdown\n"
                 f"random long/flat signals matched to 01a frequency "
                 f"(block-perm p={bp_pval:.3f}, percentile={bp_pct:.1f})")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig("charts/random_signal/null_distribution_drawdown.png", dpi=130)
    plt.close(fig)
    print("Saved -> charts/random_signal/null_distribution_drawdown.png")

    return result


def run_agent_baseline():
    """GE 2015-2023: 200 random long/flat signals matched to the 01a_edgar
    reference trade count -> null Sharpe distribution vs the reference.

    NOTE: phase_c agent_edgar made 0 trades / 0 Sharpe (Anthropic API was
    blocked when phase_c ran -> agent never traded). We therefore use the
    algorithmic reference 01a_edgar on the same window (76 trades) as the
    meaningful comparison target, and report agent_edgar's blocked state.
    """
    START = pd.Timestamp("2015-01-01")
    data = load(TICKER)
    data = data[data.index >= START]
    n = len(data)
    full_pos = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))

    # reference: real 01a strategy on this window
    eng = BacktestEngine(initial_capital=CAP, commission=COMMISSION, slippage=SLIPPAGE)
    eng.run(data, make_strategy(TICKER, data, initial_capital=CAP), warmup_periods=WARMUP)
    ref_01a = eng.calculate_metrics()
    ref_trades = int(ref_01a["num_trades"])
    ref_sharpe = float(ref_01a["sharpe_ratio"])
    n_switches_target = ref_trades  # ~switches to match

    # agent_edgar recorded result (from phase_c.json): blocked -> flat
    agent_edgar_recorded = {"sharpe_ratio": 0.0, "num_trades": 0, "note": "API blocked when phase_c ran; agent stayed flat"}

    print(f"[agent-baseline] GE {data.index[0].date()}..{data.index[-1].date()} "
          f"({n} bars) | 01a_edgar ref: trades={ref_trades} sharpe={ref_sharpe:.4f}")

    rng = np.random.default_rng(SEED + 7)
    n_pairs = max(1, ref_trades // 2)  # ~entries == ~exits, total switches ~ ref_trades

    sharpes, dds, rets, sw = [], [], [], []
    for _ in range(200):
        p = random_switch_path(n, full_pos, n_pairs, WARMUP, rng)
        m = backtest_positions(data, p)
        sharpes.append(m["sharpe_ratio"]); dds.append(m["max_drawdown"])
        rets.append(m["total_return"]); sw.append(count_switches(p))

    sharpes = np.array(sharpes)
    ref_pct = percentile_of(ref_sharpe, sharpes)          # where 01a_edgar sits
    ref_p = float((sharpes >= ref_sharpe).mean())          # frac random >= ref sharpe
    print(f"[agent-baseline] null sharpe mean={sharpes.mean():.4f} median={np.median(sharpes):.4f} "
          f"| 01a_edgar pct={ref_pct:.1f} (frac random >= ref = {ref_p:.3f}) | mean switches={np.mean(sw):.0f}")

    return {
        "window": f"{data.index[0].date()}..{data.index[-1].date()}",
        "n_bars": n,
        "n_sim": 200,
        "target_trade_count": ref_trades,
        "entry_exit_pairs": n_pairs,
        "ref_01a_edgar": {
            "sharpe_ratio": ref_sharpe,
            "max_drawdown": float(ref_01a["max_drawdown"]),
            "total_return": float(ref_01a["total_return"]),
            "num_trades": ref_trades,
        },
        "agent_edgar_recorded": agent_edgar_recorded,
        "null_sharpe": summarize(sharpes),
        "null_max_drawdown": summarize(np.array(dds)),
        "mean_switches": float(np.mean(sw)),
        "ref_01a_edgar_sharpe_percentile": ref_pct,
        "frac_random_geq_ref_sharpe": ref_p,
    }


def random_switch_path(n, full_pos, n_pairs, warmup, rng):
    """Random long/flat path built from n_pairs entry+exit points placed
    uniformly at random over [warmup, n). Yields ~2*n_pairs switches."""
    out = np.zeros(n, dtype=np.int64)
    if n_pairs <= 0:
        return out
    # choose 2*n_pairs distinct change-points, sort, then alternate flat/long
    k = min(2 * n_pairs, n - warmup - 1)
    pts = np.sort(rng.choice(np.arange(warmup, n), size=k, replace=False))
    state = 0
    prev = warmup
    for cp in pts:
        out[prev:cp] = state
        state = full_pos if state == 0 else 0
        prev = cp
    out[prev:] = state
    out[:warmup] = 0
    return out


def main():
    print("=" * 70)
    print("W1.4 — Random-Signal Monte-Carlo Control")
    print("=" * 70)
    full = run_full_history_control()
    print("-" * 70)
    agent = run_agent_baseline()

    out = {"full_history_control": full, "agent_baseline": agent}
    Path("results").mkdir(exist_ok=True)
    Path("results/random_signal_control.json").write_text(json.dumps(out, indent=2, default=str))
    print("\nSaved -> results/random_signal_control.json")


if __name__ == "__main__":
    main()
