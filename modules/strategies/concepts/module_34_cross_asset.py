"""
module_34_cross_asset.py — Do cross-asset moves predict next-day SPY?

Question: does the PRIOR-day daily return of bond yields (^TNX, the 10y
Treasury yield index), the US dollar (DX-Y.NYB, the DXY index), or gold (GLD)
predict the NEXT-day SPY return? The classic "risk-on" intuition is that when
yields fall and the dollar falls, risk assets (SPY) do well the next day.

Method
------
1. Fetch daily adjusted-close return panel (yfinance via data_loader.load,
   which auto-adjusts and strips the 2024+ hold-out) for SPY plus the three
   cross-asset signals, 2005-01-01 .. 2023-12-31.
       - ^TNX:     daily pct-change of the 10y yield LEVEL ("yields fell" = neg)
       - DX-Y.NYB: daily pct-change of the dollar index ("dollar fell" = neg)
       - GLD:      daily pct-change of the gold ETF
   ^TNX is a yield index, not a price; its return is the change in the level.
2. Report the LAGGED correlation of each cross-asset return (shifted +1 day)
   with the same-day SPY return. The .shift(1) guarantees the signal is the
   asset's PRIOR-day return — no look-ahead, never contemporaneous.
3. Test simple, economically-motivated LONG/FLAT rules on SPY using only the
   prior day's cross-asset return(s), e.g. go LONG SPY when the prior-day
   dollar fell and/or yields fell (risk-on), flat otherwise. Pick the best 1-2
   by Sharpe and build their daily NET return streams, charging costs on
   turnover (COST_PER_TURN * |position change|).
4. Score every stream with portfolio_engine.metrics_from_returns and compare
   to SPY buy-and-hold over the identical rows.

Deliberately NOT run through BacktestEngine (per task): this is a raw
return-stream study scored with the shared metrics function.

CAUTION (honesty): cross-asset relationships among liquid, heavily-watched
macro assets are largely priced in. We test several rules and report the best,
so the strongest result is exposed to data-snooping / multiple-comparison bias.
Expect weak / statistically insignificant edges; treat as a likely null.
"""

import json
import math
import os

import numpy as np
import pandas as pd

from modules.data_loader import load
from modules.portfolio_engine import metrics_from_returns

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

START = "2005-01-01"
END = "2023-12-31"            # inclusive; hold-out (2024+) is stripped by load() too
COST_PER_TURN = 0.0015        # charged on |position change| each day

# SPY is the asset we trade. The other three are the prior-day cross-asset
# signals. DX-Y.NYB (DXY index) is preferred over UUP: longer history, no
# tracking error / expense drag. GLD is the liquid gold ETF.
TARGET = "SPY"
SIGNALS = ["^TNX", "DX-Y.NYB", "GLD"]
ALL_TICKERS = [TARGET] + SIGNALS

# Friendly labels for the JSON / report.
LABELS = {"^TNX": "yield_10y", "DX-Y.NYB": "dollar_dxy", "GLD": "gold"}

RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_34.json"
)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def _returns_panel():
    """Daily return panel (dates x tickers) over [START, END].

    Returns (panel, dropped) where `dropped` lists any ticker that failed to
    load. For ^TNX the return is the pct-change of the yield LEVEL.
    """
    cols = {}
    dropped = []
    for t in ALL_TICKERS:
        try:
            df = load(t)  # include_holdout=False -> 2024+ already stripped
            close = df["Close"].copy()
            close = close[(close.index >= START) & (close.index <= END)]
            cols[t] = close.pct_change()
        except Exception as e:  # drop a failed ticker and note it
            dropped.append({"ticker": t, "error": repr(e)})
    panel = pd.DataFrame(cols)
    # Defensive: enforce the hold-out strip again at the panel level.
    panel = panel[panel.index < "2024-01-01"]
    return panel, dropped


# ---------------------------------------------------------------------------
# Lagged correlation of prior-day signal vs next-day SPY
# ---------------------------------------------------------------------------

def _pearson_with_pvalue(x: pd.Series, y: pd.Series):
    """Pearson r and a two-sided p-value (t-approx) on the common, finite sample."""
    pair = pd.concat([x, y], axis=1).dropna()
    n = len(pair)
    if n < 30:
        return float("nan"), float("nan"), n
    a = pair.iloc[:, 0].to_numpy()
    b = pair.iloc[:, 1].to_numpy()
    if a.std() == 0 or b.std() == 0:
        return float("nan"), float("nan"), n
    r = float(np.corrcoef(a, b)[0, 1])
    if abs(r) >= 1.0:
        p = 0.0
    else:
        t = r * math.sqrt((n - 2) / (1 - r * r))
        p = 2.0 * (1.0 - _norm_cdf(abs(t)))
    return r, float(p), n


def _norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def lagged_correlations(panel: pd.DataFrame):
    """corr( signal.return[t-1], SPY.return[t] ) for each available signal."""
    spy = panel[TARGET]
    out = []
    for s in SIGNALS:
        if s not in panel.columns:
            continue
        r, p, n = _pearson_with_pvalue(panel[s].shift(1), spy)
        out.append({
            "signal": s,
            "label": LABELS[s],
            "lagged_corr_with_next_day_SPY": _round(r),
            "p_value": _round(p, 4),
            "n": n,
        })
    return out


# ---------------------------------------------------------------------------
# Trading rules (SPY, long/flat, prior-day cross-asset signals only)
# ---------------------------------------------------------------------------

def _net_from_position(panel, pos):
    """Given a daily SPY position series (in {0,1}), build NET + GROSS streams.

    Position at row t is applied to SPY's SAME-day return at t. The position is
    derived purely from signal returns at t-1 (one full day earlier), so it is
    known at the close of t-1 -> no look-ahead. Costs = COST_PER_TURN * |dpos|.
    """
    spy = panel[TARGET]
    valid = spy.notna() & pos.notna()
    pos = pos[valid].astype(float)
    spy = spy[valid]
    gross = pos * spy
    turnover = pos.diff().abs().fillna(pos.abs())  # first entry counted
    cost = COST_PER_TURN * turnover
    net = gross - cost
    return net.fillna(0.0), gross.fillna(0.0), pos


def build_rules(panel):
    """Construct candidate LONG/FLAT SPY rules from prior-day cross-asset moves.

    Each rule maps the prior-day (shift(1)) signal return(s) to a SPY position
    in {0, 1}. "Risk-on" = go long when the named asset(s) fell yesterday.
    """
    yld = panel["^TNX"].shift(1) if "^TNX" in panel else None
    usd = panel["DX-Y.NYB"].shift(1) if "DX-Y.NYB" in panel else None
    gld = panel["GLD"].shift(1) if "GLD" in panel else None

    specs = []

    # Single-signal risk-on rules: long SPY when the asset FELL yesterday.
    if usd is not None:
        specs.append(("dollar_fell", "Long SPY when prior-day dollar (DXY) fell, else flat",
                      (usd < 0).astype(float)))
    if yld is not None:
        specs.append(("yields_fell", "Long SPY when prior-day 10y yield fell, else flat",
                      (yld < 0).astype(float)))
    if gld is not None:
        # Gold up is often a risk-OFF / fear signal, so the risk-on proxy is gold falling.
        specs.append(("gold_fell", "Long SPY when prior-day gold fell, else flat",
                      (gld < 0).astype(float)))

    # Combined risk-on rule: long only when BOTH dollar and yields fell.
    if usd is not None and yld is not None:
        specs.append(("dollar_and_yields_fell",
                      "Long SPY when prior-day dollar AND 10y yield both fell, else flat",
                      ((usd < 0) & (yld < 0)).astype(float)))

    # Looser combined rule: long when EITHER dollar or yields fell.
    if usd is not None and yld is not None:
        specs.append(("dollar_or_yields_fell",
                      "Long SPY when prior-day dollar OR 10y yield fell, else flat",
                      ((usd < 0) | (yld < 0)).astype(float)))

    rules = []
    for name, desc, raw_pos in specs:
        # raw_pos is NaN on warmup rows (signal NaN); treat NaN as flat (0).
        pos = raw_pos.where(raw_pos.notna(), 0.0)
        net, gross, pos_used = _net_from_position(panel, pos)
        n_changes = int((pos_used.diff().fillna(pos_used).abs() > 0).sum())
        rules.append({
            "name": name,
            "description": desc,
            "n_days": int(len(net)),
            "n_position_changes": n_changes,
            "pct_days_long": _round(float(pos_used.mean())),
            "net_metrics": metrics_from_returns(net),
            "gross_metrics": metrics_from_returns(gross),
            "_net": net,  # internal, stripped before JSON
        })
    return rules


def spy_buyhold(panel, index):
    """SPY buy-and-hold benchmark over the same rows (no costs: single entry)."""
    r = panel[TARGET].reindex(index).fillna(0.0)
    return metrics_from_returns(r)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _round(x, nd=6):
    if x is None:
        return None
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    return round(float(x), nd)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    panel, dropped = _returns_panel()
    if TARGET not in panel.columns:
        raise RuntimeError(f"Target {TARGET} failed to load; cannot proceed. Dropped: {dropped}")

    corrs = lagged_correlations(panel)
    rules = build_rules(panel)

    # Rank rules by net Sharpe; keep the best 1-2 for the headline comparison.
    ranked = sorted(rules, key=lambda d: d["net_metrics"]["sharpe_ratio"], reverse=True)
    best = ranked[: min(2, len(ranked))]

    # Benchmark over the rows the best rule actually trades.
    bench_index = best[0]["_net"].index if best else panel[TARGET].dropna().index
    buyhold = spy_buyhold(panel, bench_index)

    # Strip internal series before serialising.
    for r in rules:
        r.pop("_net", None)

    n_rules = len(rules)
    results = {
        "module": "module_34_cross_asset",
        "description": "Do prior-day bond yield / dollar / gold returns predict next-day SPY? "
                       "Lagged correlations + simple risk-on LONG/FLAT rules vs SPY buy-and-hold.",
        "params": {
            "start": START,
            "end": END,
            "cost_per_turnover": COST_PER_TURN,
            "target": TARGET,
            "signals": SIGNALS,
            "n_rules_tested": n_rules,
        },
        "dropped_tickers": dropped,
        "data_span": {
            "start": str(panel.dropna(how="all").index[0].date()),
            "end": str(panel.dropna(how="all").index[-1].date()),
            "n_rows": int(len(panel)),
        },
        "lagged_correlations": corrs,
        "trading_rules": rules,
        "best_rules": [r["name"] for r in best],
        "spy_buyhold_metrics": buyhold,
        "caveats": (
            "Cross-asset macro relationships among liquid, heavily-watched assets are "
            f"largely priced in. {n_rules} rules were tested and the best reported, so "
            "the strongest result is exposed to data-snooping / multiple-comparison bias "
            "and no p-value adjustment was applied. Treat weak results as a likely null."
        ),
    }

    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2, default=lambda o: None
                  if isinstance(o, float) and (math.isnan(o) or math.isinf(o)) else o)
    return results


if __name__ == "__main__":
    res = run()
    print(json.dumps(res, indent=2))
