"""
module_28_lead_lag.py — Lead-lag cross-correlation detection (stat-arb).

Question: does the PAST daily return of one liquid US asset (the "lead")
predict the FUTURE daily return of another (the "follower")? If a stable
lead->follow relationship exists at some lag k, we can position in the
follower today using the lead's return from k days ago.

Method
------
1. Fetch daily adjusted-close returns (yfinance via data_loader.load, which
   auto-adjusts and strips the 2024+ hold-out) for a set of plausibly
   lead-lag related assets, 2010-01-01 .. 2023-12-31.
2. For each candidate (lead, follow) ordered pair, compute the correlation
   between lead.return.shift(k) and follow.return for k = 1..5 days. The
   .shift(k) guarantees we only ever use the lead's PAST return (no
   look-ahead, never the contemporaneous lead). Record the best |corr| lag.
3. For the strongest 1-2 relationships, build a trading rule:
       position_in_follower(t) = sign(lead.return(t-k))
   held until the sign flips. Build the daily return stream and charge
   costs on turnover (0.0015 * |position change|).
4. Score the return stream with portfolio_engine.metrics_from_returns.

Deliberately NOT run through BacktestEngine (per task): this is a raw
return-stream study scored with the shared metrics function.

CAUTION (honesty): lead-lag in liquid US equities is largely arbitraged
away. We test 5 lags x many ordered pairs, so the best result is subject to
data-snooping bias. Expect weak / statistically insignificant edges and
treat this as a likely null result.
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

START = "2010-01-01"
END = "2023-12-31"            # inclusive; hold-out (2024+) is stripped by load() too
LAGS = [1, 2, 3, 4, 5]
COST_PER_TURN = 0.0015        # charged on |position change| each day

# Plausibly lead-lag related liquid assets.
#   FCX is the copper proxy (HG=F futures are flaky/illiquid on yfinance);
#   ^TNX is the 10y Treasury yield index.
TICKERS = ["SPY", "QQQ", "SMH", "AAPL", "NVDA", "XLK", "FCX", "^TNX"]

# Candidate ordered (lead -> follow) pairs with an economic rationale.
# Direction matters: we test whether LEAD's past return predicts FOLLOW.
CANDIDATE_PAIRS = [
    ("SMH", "NVDA"),    # semis index -> single semi name
    ("SMH", "AAPL"),    # semis -> large-cap tech
    ("NVDA", "SMH"),    # bellwether semi -> semis index
    ("SPY", "QQQ"),     # broad market -> tech-heavy index
    ("SPY", "AAPL"),    # broad market -> single name
    ("QQQ", "SMH"),     # tech index -> semis
    ("XLK", "SMH"),     # tech sector -> semis
    ("XLK", "NVDA"),    # tech sector -> single semi
    ("FCX", "SMH"),     # copper/cyclical proxy -> semis (global cycle)
    ("FCX", "SPY"),     # copper proxy -> broad market
    ("^TNX", "XLK"),    # rates -> long-duration tech
    ("^TNX", "SPY"),    # rates -> broad market
]

RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_28.json"
)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def _returns_panel():
    """Daily adjusted-close return panel (dates x tickers) over [START, END]."""
    cols = {}
    for t in TICKERS:
        df = load(t)  # include_holdout=False -> 2024+ already stripped
        close = df["Close"].copy()
        close = close[(close.index >= START) & (close.index <= END)]
        cols[t] = close.pct_change()
    panel = pd.DataFrame(cols)
    # Defensive: enforce the hold-out strip again at the panel level.
    panel = panel[panel.index < "2024-01-01"]
    return panel


# ---------------------------------------------------------------------------
# Lead-lag correlation scan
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
    # t = r*sqrt((n-2)/(1-r^2)); two-sided p via normal approx (n large here).
    if abs(r) >= 1.0:
        p = 0.0
    else:
        t = r * math.sqrt((n - 2) / (1 - r * r))
        p = 2.0 * (1.0 - _norm_cdf(abs(t)))
    return r, float(p), n


def _norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def scan_pairs(panel: pd.DataFrame):
    """For each candidate pair, correlate lead.shift(k) vs follow over k in LAGS.

    Returns a list of dicts, one per pair, with per-lag correlations and the
    best (max |r|) lag.
    """
    out = []
    for lead, follow in CANDIDATE_PAIRS:
        if lead not in panel.columns or follow not in panel.columns:
            continue
        per_lag = []
        for k in LAGS:
            r, p, n = _pearson_with_pvalue(panel[lead].shift(k), panel[follow])
            per_lag.append({"lag": k, "corr": _round(r), "p_value": _round(p, 4), "n": n})
        valid = [d for d in per_lag if not (d["corr"] is None or
                                            (isinstance(d["corr"], float) and math.isnan(d["corr"])))]
        best = max(valid, key=lambda d: abs(d["corr"])) if valid else None
        out.append({
            "lead": lead,
            "follow": follow,
            "per_lag": per_lag,
            "best_lag": best["lag"] if best else None,
            "best_corr": best["corr"] if best else None,
            "best_p_value": best["p_value"] if best else None,
        })
    return out


# ---------------------------------------------------------------------------
# Trading rule
# ---------------------------------------------------------------------------

def build_rule_returns(panel, lead, follow, k, mode="long_short"):
    """Daily NET return stream for: position(follower) = sign(lead.return[t-k]).

    Held until the signal flips. No look-ahead: the signal at row t uses the
    lead's return from k rows earlier, and is applied to the follower's
    SAME-day return at t. (The signal is fully known at t-1's close since it
    depends only on returns up to t-k.)

    mode: "long_short" -> position in {-1, 0, +1} = sign(lead lag)
          "long_flat"   -> position in {0, +1}    = max(sign, 0)
    Costs: COST_PER_TURN * |position change| charged on the day the position
    changes.
    """
    sig = np.sign(panel[lead].shift(k))            # signal known by t-k
    if mode == "long_flat":
        sig = sig.clip(lower=0.0)
    pos = sig.fillna(0.0)

    follow_ret = panel[follow]
    gross = pos * follow_ret
    turnover = pos.diff().abs().fillna(pos.abs())  # first nonzero entry counted
    cost = COST_PER_TURN * turnover
    net = (gross - cost)

    # Restrict to rows where everything is defined (drop warmup NaNs from ret/shift).
    valid = follow_ret.notna() & panel[lead].shift(k).notna()
    net = net[valid].fillna(0.0)
    gross = gross[valid].fillna(0.0)
    return net, gross, pos[valid]


def _round(x, nd=6):
    if x is None:
        return None
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    return round(float(x), nd)


def follower_buyhold(panel, follow, index):
    """Buy-and-hold benchmark of the follower over the same rows."""
    r = panel[follow].reindex(index).fillna(0.0)
    return metrics_from_returns(r)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    panel = _returns_panel()
    scan = scan_pairs(panel)

    # Rank pairs by |best_corr|; take the strongest 2 for the trading rule.
    ranked = sorted(
        [s for s in scan if s["best_corr"] is not None],
        key=lambda s: abs(s["best_corr"]),
        reverse=True,
    )
    top = ranked[:2]

    rules = []
    for s in top:
        lead, follow, k = s["lead"], s["follow"], s["best_lag"]
        for mode in ("long_short", "long_flat"):
            net, gross, pos = build_rule_returns(panel, lead, follow, k, mode=mode)
            n_flips = int((pos.diff().fillna(pos).abs() > 0).sum())
            rules.append({
                "lead": lead,
                "follow": follow,
                "lag": k,
                "mode": mode,
                "n_days": int(len(net)),
                "n_position_changes": n_flips,
                "best_corr": s["best_corr"],
                "best_p_value": s["best_p_value"],
                "net_metrics": metrics_from_returns(net),
                "gross_metrics": metrics_from_returns(gross),
                "follower_buyhold_metrics": follower_buyhold(panel, follow, net.index),
            })

    n_tests = len(CANDIDATE_PAIRS) * len(LAGS)
    results = {
        "module": "module_28_lead_lag",
        "description": "Lead-lag cross-correlation of daily returns; trading rule on best lag.",
        "params": {
            "start": START,
            "end": END,
            "lags_tested": LAGS,
            "cost_per_turnover": COST_PER_TURN,
            "tickers": TICKERS,
            "n_candidate_pairs": len(CANDIDATE_PAIRS),
            "n_tests_total": n_tests,
        },
        "data_span": {
            "start": str(panel.dropna(how="all").index[0].date()),
            "end": str(panel.dropna(how="all").index[-1].date()),
            "n_rows": int(len(panel)),
        },
        "correlation_scan": scan,
        "trading_rules": rules,
        "caveats": (
            "Lead-lag in liquid US equities is largely arbitraged away. "
            f"{n_tests} lag x pair combinations were tested, so the strongest "
            "result is exposed to data-snooping / multiple-comparison bias and "
            "no p-value adjustment was applied. Treat weak results as a likely null."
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
