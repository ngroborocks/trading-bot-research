"""
module_18_crypto.py — Crypto-stock correlation / lead-lag (alt-data).

Question: does Bitcoin LEAD US tech stocks? i.e. does BTC's PAST daily return
predict the FUTURE daily return of QQQ / NVDA / AAPL? If a stable BTC->tech
lead-lag relationship exists, we could position in tech today using BTC's
return from a prior day.

Method
------
1. Fetch BTC-USD daily history via yfinance (cached to data/BTC-USD.parquet,
   2024+ hold-out stripped by data_loader.load), plus cached SPY/QQQ/NVDA/AAPL.
   Restrict the panel to 2015-01-01 .. 2023-12-31 (BTC-USD on yfinance starts
   2014-09; we use the clean 2015+ window).
2. For each tech ticker, compute the Pearson correlation between
   BTC.return.shift(k) and tech.return for k = 1, 2, 3 days. The .shift(k)
   guarantees only BTC's PAST return is used (no contemporaneous, no
   look-ahead). The k=0 contemporaneous correlation is reported for context
   only (NOT tradable).
3. Trading rule on the best (ticker, lag): position_in_tech(t) =
   sign(BTC.return[t-k]), held until the sign flips. Build the daily NET
   return stream charging costs on turnover (0.0015 * |position change|).
   Two modes: long_flat ({0,+1}) and long_short ({-1,0,+1}).
4. Score each stream with portfolio_engine.metrics_from_returns and compare
   to QQQ buy-and-hold over the same rows.

Deliberately NOT run through BacktestEngine (per task): a raw return-stream
study scored with the shared metrics function.

CAUTION (honesty): BTC-tech correlation ROSE post-2020, but it is mostly
CONTEMPORANEOUS — genuine BTC->tech lead-lag at a daily horizon is weak and
largely arbitraged. We test 3 lags x 3 tickers, so the strongest result is
exposed to data-snooping / multiple-comparison bias. Expect a weak / likely
null edge and report it honestly.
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

START = "2015-01-01"
END = "2023-12-31"            # inclusive; hold-out (2024+) is stripped by load() too
LAGS = [1, 2, 3]             # BTC leads tech by 1-3 days
COST_PER_TURN = 0.0015        # charged on |position change| each day

LEAD = "BTC-USD"
TECH = ["QQQ", "NVDA", "AAPL"]
BENCH = "QQQ"                 # buy-and-hold comparison

RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_18.json"
)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def _returns_panel():
    """Daily adjusted-close return panel (dates x tickers) over [START, END].

    BTC trades 7 days/week; equities don't. We align all series on the EQUITY
    trading calendar (inner-join on tech dates) so a BTC return on row t is the
    return realised over the day(s) ending at that equity close. The .shift()
    for lagging is then applied on this aligned calendar.
    """
    cols = {}
    for t in [LEAD] + TECH:
        df = load(t)  # include_holdout=False -> 2024+ already stripped, BTC cached on first call
        close = df["Close"].copy()
        close = close[(close.index >= START) & (close.index <= END)]
        cols[t] = close.pct_change()
    # Align on equity calendar: drop rows where any equity return is missing,
    # keep BTC's return as-of that equity date (BTC has more rows than equities).
    panel = pd.DataFrame(cols)
    # Defensive: re-enforce the hold-out strip at panel level.
    panel = panel[panel.index < "2024-01-01"]
    # Use the equity trading days (rows where the benchmark return exists).
    panel = panel[panel[BENCH].notna()]
    return panel


# ---------------------------------------------------------------------------
# Lagged correlation scan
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


def scan(panel: pd.DataFrame):
    """For each tech ticker: contemporaneous (k=0, context only) + lagged
    (k in LAGS) correlation of BTC.return.shift(k) vs tech.return.

    Returns a list of dicts, one per ticker, with per-lag correlations and the
    best LAGGED (k>=1, tradable) lag by max |r|.
    """
    out = []
    for follow in TECH:
        contemp_r, contemp_p, contemp_n = _pearson_with_pvalue(panel[LEAD], panel[follow])
        per_lag = []
        for k in LAGS:
            r, p, n = _pearson_with_pvalue(panel[LEAD].shift(k), panel[follow])
            per_lag.append({"lag": k, "corr": _round(r), "p_value": _round(p, 4), "n": n})
        valid = [d for d in per_lag if d["corr"] is not None]
        best = max(valid, key=lambda d: abs(d["corr"])) if valid else None
        out.append({
            "follow": follow,
            "contemporaneous_corr": _round(contemp_r),   # k=0, NOT tradable, context only
            "contemporaneous_p_value": _round(contemp_p, 4),
            "per_lag": per_lag,
            "best_lag": best["lag"] if best else None,
            "best_corr": best["corr"] if best else None,
            "best_p_value": best["p_value"] if best else None,
        })
    return out


# ---------------------------------------------------------------------------
# Trading rule
# ---------------------------------------------------------------------------

def build_rule_returns(panel, follow, k, mode="long_flat"):
    """Daily NET return stream for: position(tech) = sign(BTC.return[t-k]).

    Held until the signal flips. No look-ahead: the signal at row t uses BTC's
    return from k rows earlier (fully known before t's close), applied to the
    tech ticker's SAME-day return at t.

    mode: "long_short" -> position in {-1, 0, +1} = sign(BTC lag)
          "long_flat"   -> position in {0, +1}    = max(sign, 0)
    Costs: COST_PER_TURN * |position change| on the day the position changes.
    """
    sig = np.sign(panel[LEAD].shift(k))
    if mode == "long_flat":
        sig = sig.clip(lower=0.0)
    pos = sig.fillna(0.0)

    follow_ret = panel[follow]
    gross = pos * follow_ret
    turnover = pos.diff().abs().fillna(pos.abs())   # first nonzero entry counted
    cost = COST_PER_TURN * turnover
    net = gross - cost

    valid = follow_ret.notna() & panel[LEAD].shift(k).notna()
    net = net[valid].fillna(0.0)
    gross = gross[valid].fillna(0.0)
    return net, gross, pos[valid]


def _round(x, nd=6):
    if x is None:
        return None
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    return round(float(x), nd)


def bench_buyhold(panel, index):
    """Buy-and-hold benchmark (QQQ) over the same rows."""
    r = panel[BENCH].reindex(index).fillna(0.0)
    return metrics_from_returns(r)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    panel = _returns_panel()
    scan_res = scan(panel)

    # Build the trading rule on EVERY (ticker, best-lag) and both modes, then
    # report all so the snooping is transparent (best is picked honestly after).
    rules = []
    for s in scan_res:
        follow, k = s["follow"], s["best_lag"]
        if k is None:
            continue
        for mode in ("long_flat", "long_short"):
            net, gross, pos = build_rule_returns(panel, follow, k, mode=mode)
            n_flips = int((pos.diff().fillna(pos).abs() > 0).sum())
            rules.append({
                "follow": follow,
                "lag": k,
                "mode": mode,
                "n_days": int(len(net)),
                "n_position_changes": n_flips,
                "best_corr": s["best_corr"],
                "best_p_value": s["best_p_value"],
                "net_metrics": metrics_from_returns(net),
                "gross_metrics": metrics_from_returns(gross),
            })

    # Identify the single best rule by net Sharpe (honest post-hoc pick).
    best_rule = max(rules, key=lambda r: r["net_metrics"]["sharpe_ratio"]) if rules else None

    bench_metrics = bench_buyhold(panel, panel.index)

    n_tests = len(TECH) * len(LAGS)
    results = {
        "module": "module_18_crypto",
        "description": "BTC->tech lead-lag: lagged correlations + sign-of-prior-BTC-return trading rule.",
        "params": {
            "start": START,
            "end": END,
            "lags_tested": LAGS,
            "cost_per_turnover": COST_PER_TURN,
            "lead": LEAD,
            "tech_tickers": TECH,
            "benchmark": BENCH,
            "n_tests_total": n_tests,
        },
        "data_span": {
            "start": str(panel.index[0].date()),
            "end": str(panel.index[-1].date()),
            "n_rows": int(len(panel)),
        },
        "correlation_scan": scan_res,
        "trading_rules": rules,
        "best_rule_by_net_sharpe": best_rule,
        "benchmark_buyhold": {"ticker": BENCH, "metrics": bench_metrics},
        "caveats": (
            "BTC-tech correlation rose post-2020 but is mostly CONTEMPORANEOUS; "
            "genuine daily BTC->tech lead-lag is weak and largely arbitraged. "
            f"{n_tests} lag x ticker combinations were tested with no p-value "
            "adjustment, so the strongest result is exposed to data-snooping / "
            "multiple-comparison bias. Treat weak results as a likely null."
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
