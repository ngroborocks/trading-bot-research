"""
module_35_putcall.py — options put/call ratio EXTREMES, contrarian (LONG/FLAT).

Idea being tested
-----------------
Sentiment / contrarian folklore: when the equity (or total) put/call ratio
spikes to an EXTREME high, options buyers are unusually fearful (buying puts);
contrarians read that as capitulation and go LONG, expecting mean reversion.
We test the entry: prior-day fear at a top-decile extreme -> hold SPY long for
N trading days, then return to cash.

DATA HONESTY — real PCR vs. VIX proxy
-------------------------------------
The intended input is the CBOE *total* (or *equity*) put/call ratio. As of the
build date the historical CBOE put/call series is NOT freely downloadable:
the CBOE CDN CSV/JSON endpoints (e.g. cdn.cboe.com/.../PCALL.csv) return HTTP
403 Access Denied, and the public daily-statistics page is a JavaScript app that
exposes only a single day (no 2020-2023 historical CSV). See `try_fetch_cboe_pcr`
which probes those endpoints and records the verbatim outcome.

Rather than fabricate a series or rely on a tiny recent sample, this module:
  (a) is REAL-TIME / real-PCR READY — `load_pcr_series()` will read a put/call
      series from data/put_call_ratio.{parquet,csv} (or any path you pass) if one
      is supplied, and run the identical contrarian test on it; and
  (b) when no real PCR is present, falls back to a DOCUMENTED PROXY: the VIX
      level as a fear gauge (^VIX via yfinance, cached data/VIX.parquet). High VIX
      ~ high fear ~ extreme put buying. The result is reported explicitly as a
      *proxy*, not as a put/call-ratio result.

The output JSON's "signal_source" field states which path was taken
("real_put_call_ratio" or "vix_proxy"). Nothing is fabricated; if neither a real
PCR nor VIX can be obtained the run raises.

Method (whichever fear series is used, call it F)
-------------------------------------------------
1. Fear extreme = F is in its TOP DECILE. To avoid look-ahead the decile cut is
   an EXPANDING (trailing-only) 90th percentile of F up to and including t-1.
   On any day t where F[t-1] >= that trailing cut, we ENTER long SPY and hold for
   the next N trading days (position 1), else flat (0). Overlapping triggers just
   keep/refresh the N-day hold. The position is built entirely from F[t-1] and
   earlier, so it is known at the close of t-1 -> no look-ahead.
2. Build the daily NET SPY return stream (cost COST_PER_TURN * |position change|)
   and score it with portfolio_engine.metrics_from_returns, vs SPY buy & hold
   over the identical rows. We also report a GROSS (cost-free) variant.
3. A few hold lengths N are tried (3, 5, 10, 21). Trying several and reporting the
   best is data-snooping, so ALL are reported. We also report, clearly labelled, a
   full-sample (in-sample) 90th-percentile threshold variant purely to show how
   much the trailing-vs-in-sample choice matters — it is NOT the headline.

CAUTION (honesty)
-----------------
- The VIX proxy is NOT the put/call ratio. VIX is implied vol (price of options),
  the PCR is a volume ratio; they co-move with fear but are different series, so a
  proxy result says little about whether the *actual* PCR rule works.
- Multiple hold lengths N (x trailing/in-sample thresholds) are tested -> the best
  is exposed to data-snooping / multiple-comparison bias; no p-value adjustment.
- Contrarian "buy fear" rules are heavily studied and largely arbitraged; treat
  weak edges as a likely null.
"""

import json
import math
import os

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from modules.data_loader import load
from modules.portfolio_engine import metrics_from_returns

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

START = "2005-01-01"
END = "2023-12-31"            # inclusive; hold-out (2024+) stripped everywhere
COST_PER_TURN = 0.0015        # charged on |position change| each day
TARGET = "SPY"

EXTREME_QUANTILE = 0.90       # "extreme fear" = top decile of the fear series
MIN_TRAIL = 252               # need >=1y of trailing data before a decile is valid
HOLD_DAYS = [3, 5, 10, 21]    # contrarian hold lengths to report

_HOLDOUT_START = "2024-01-01"
_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
_VIX_CACHE = os.path.join(_DATA_DIR, "VIX.parquet")
# Real-PCR scaffold: if a user drops a put/call series at either of these paths
# (or passes one to run()), it is used INSTEAD of the VIX proxy.
_PCR_PARQUET = os.path.join(_DATA_DIR, "put_call_ratio.parquet")
_PCR_CSV = os.path.join(_DATA_DIR, "put_call_ratio.csv")

_RESULTS = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_35.json"
)

# CBOE endpoints historically used for the put/call ratio. Probed (not trusted)
# so the JSON can record the verbatim "why we fell back to the proxy" evidence.
_CBOE_URLS = [
    "https://cdn.cboe.com/api/global/us_indices/daily_prices/PCALL.csv",
    "https://cdn.cboe.com/data/us/options/market_statistics/daily/totalpc.csv",
    "https://cdn.cboe.com/api/global/us_indices/daily_prices/_PCALL.json",
]


# ---------------------------------------------------------------------------
# Real PCR: fetch probe + loader scaffold
# ---------------------------------------------------------------------------

def try_fetch_cboe_pcr(timeout=20):
    """Probe known CBOE put/call endpoints. Returns a list of verbatim outcomes.

    This does NOT parse or trust any response — it only records status/length/
    body-snippet so the JSON honestly documents why the real PCR was unavailable.
    No fabrication: we never synthesise a series from these probes.
    """
    hdr = {"User-Agent": "Mozilla/5.0 (research)"}
    out = []
    for u in _CBOE_URLS:
        try:
            r = requests.get(u, headers=hdr, timeout=timeout)
            body = r.text[:160].replace("\n", " ").replace("\r", " ")
            looks_csv = ("," in r.text[:200]) and ("<" not in r.text[:50])
            out.append({
                "url": u,
                "status": r.status_code,
                "bytes": len(r.content),
                "looks_like_csv": bool(looks_csv),
                "body_snippet": body,
            })
        except Exception as e:
            out.append({"url": u, "error": f"{type(e).__name__}: {e}"})
    return out


def load_pcr_series(path=None):
    """Read a real put/call-ratio series if one is provided; else return None.

    Accepts an explicit `path`, or auto-detects data/put_call_ratio.parquet then
    data/put_call_ratio.csv. The file must have a date index/column and a numeric
    ratio column (first numeric column is used). 2024+ hold-out is stripped and
    the series is clipped to [START, END]. Returns a pd.Series named "pcr", or
    None if no file exists.
    """
    candidates = [path] if path else [_PCR_PARQUET, _PCR_CSV]
    for p in candidates:
        if not p or not os.path.exists(p):
            continue
        if p.endswith(".parquet"):
            df = pd.read_parquet(p)
        else:
            df = pd.read_csv(p)
        # Establish a DatetimeIndex.
        if not isinstance(df.index, pd.DatetimeIndex):
            date_col = next(
                (c for c in df.columns if str(c).lower() in ("date", "datetime", "dt")),
                df.columns[0],
            )
            df[date_col] = pd.to_datetime(df[date_col])
            df = df.set_index(date_col)
        df = df.sort_index()
        num = df.select_dtypes(include="number")
        if num.shape[1] == 0:
            raise ValueError(f"No numeric column in PCR file {p}")
        s = num.iloc[:, 0].astype(float)
        s = s[(s.index >= START) & (s.index <= END) & (s.index < _HOLDOUT_START)]
        s.name = "pcr"
        print(f"[module_35] Loaded real put/call series from {p}: {len(s):,} rows")
        return s
    return None


# ---------------------------------------------------------------------------
# VIX proxy loader (same cache convention as module_33)
# ---------------------------------------------------------------------------

def load_vix():
    """^VIX daily close (the fear proxy), cached at data/VIX.parquet, 2024+ stripped."""
    os.makedirs(_DATA_DIR, exist_ok=True)
    if os.path.exists(_VIX_CACHE):
        df = pd.read_parquet(_VIX_CACHE)
        print(f"[module_35] VIX: {len(df):,} rows from cache")
    else:
        print("[module_35] Downloading ^VIX (max history)...")
        df = yf.download("^VIX", period="max", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df.empty:
            raise ValueError("No data returned for ^VIX")
        df.to_parquet(_VIX_CACHE)
        print(f"[module_35] Saved {len(df):,} rows to {_VIX_CACHE}")
    df = df[df.index < _HOLDOUT_START]
    s = df["Close"].copy()
    s = s[(s.index >= START) & (s.index <= END)]
    s.name = "vix"
    return s


def get_fear_series(pcr_path=None):
    """Return (series, source, fetch_probe).

    Prefers a real put/call series; falls back to the documented VIX proxy.
    `fetch_probe` is the verbatim CBOE endpoint outcome list (only populated when
    we fall back, to document WHY).
    """
    pcr = load_pcr_series(pcr_path)
    if pcr is not None and len(pcr) >= MIN_TRAIL + max(HOLD_DAYS):
        return pcr, "real_put_call_ratio", None
    # No usable real PCR -> probe CBOE for the record, then use the VIX proxy.
    probe = try_fetch_cboe_pcr()
    vix = load_vix()
    return vix, "vix_proxy", probe


# ---------------------------------------------------------------------------
# Contrarian signal + scoring
# ---------------------------------------------------------------------------

def _trailing_decile_extreme(fear: pd.Series):
    """Boolean: is fear[t] >= its EXPANDING (trailing-only) 90th percentile up to t?

    Uses expanding().quantile so the cut at t uses only fear[:t] -> no look-ahead.
    The first MIN_TRAIL rows are False (not enough history to define an extreme).
    """
    cut = fear.expanding(min_periods=MIN_TRAIL).quantile(EXTREME_QUANTILE)
    extreme = fear >= cut
    extreme = extreme & cut.notna()
    return extreme


def _insample_decile_extreme(fear: pd.Series):
    """Boolean using the FULL-SAMPLE 90th percentile (look-ahead; for contrast only)."""
    cut = float(fear.quantile(EXTREME_QUANTILE))
    return fear >= cut


def _position_from_triggers(trigger_prev: pd.Series, hold_days: int, index):
    """Build a {0,1} daily position: enter on a trigger, hold `hold_days` bars.

    `trigger_prev` is already shifted (it reflects fear at t-1). Overlapping
    triggers refresh the remaining hold. Returns a position Series on `index`.
    """
    trig = trigger_prev.reindex(index).fillna(False).to_numpy().astype(bool)
    pos = np.zeros(len(index), dtype=float)
    remaining = 0
    for i in range(len(index)):
        if trig[i]:
            remaining = hold_days
        if remaining > 0:
            pos[i] = 1.0
            remaining -= 1
    return pd.Series(pos, index=index)


def _net_gross(spy_ret: pd.Series, pos: pd.Series):
    """NET and GROSS daily streams for a {0,1} position applied to SPY same-day return."""
    common = spy_ret.index.intersection(pos.index)
    r = spy_ret.loc[common]
    p = pos.loc[common].astype(float)
    gross = p * r
    turnover = p.diff().abs().fillna(p.abs())   # first entry counted
    net = gross - COST_PER_TURN * turnover
    return net.fillna(0.0), gross.fillna(0.0), p


def _eval_rule(fear, spy_ret, extreme_bool, hold_days, index):
    """One contrarian rule: extreme fear at t-1 -> long N days. Returns a result dict."""
    trigger_prev = extreme_bool.shift(1)        # fear[t-1] decides position at t
    pos = _position_from_triggers(trigger_prev, hold_days, index)
    net, gross, p = _net_gross(spy_ret, pos)
    n_entries = int(((p.diff().fillna(p) > 0)).sum())
    return {
        "hold_days": hold_days,
        "n_days": int(len(net)),
        "n_entries": n_entries,
        "pct_days_long": _round(float(p.mean())),
        "net_metrics": metrics_from_returns(net),
        "gross_metrics": metrics_from_returns(gross),
        "_net": net,
    }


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

def run(pcr_path=None):
    fear, source, fetch_probe = get_fear_series(pcr_path)

    spy = load(TARGET)["Close"]
    spy = spy[(spy.index >= START) & (spy.index <= END)]
    spy_ret = spy.pct_change()

    # Common trading calendar (fear days that also have an SPY price).
    index = spy_ret.index.intersection(fear.index)
    fear = fear.reindex(index)
    spy_ret = spy_ret.reindex(index)

    extreme_trail = _trailing_decile_extreme(fear)
    extreme_insmp = _insample_decile_extreme(fear)

    trailing_rules, insample_rules = [], []
    for n in HOLD_DAYS:
        trailing_rules.append(_eval_rule(fear, spy_ret, extreme_trail, n, index))
        insample_rules.append(_eval_rule(fear, spy_ret, extreme_insmp, n, index))

    # SPY buy & hold over the identical rows.
    buyhold = metrics_from_returns(spy_ret.fillna(0.0))

    # Headline = best TRAILING rule by net Sharpe (trailing = the no-look-ahead one).
    ranked = sorted(trailing_rules, key=lambda d: d["net_metrics"]["sharpe_ratio"], reverse=True)
    best = ranked[0] if ranked else None
    best_hold = best["hold_days"] if best else None

    for r in trailing_rules + insample_rules:
        r.pop("_net", None)

    n_rules = len(trailing_rules) + len(insample_rules)
    results = {
        "module": "module_35_putcall",
        "description": (
            "Contrarian options put/call EXTREMES: when the fear series is in its "
            "top decile (extreme put buying), go LONG SPY for N days expecting mean "
            "reversion. Scored as a daily return stream vs SPY buy & hold."
        ),
        "signal_source": source,
        "signal_source_note": (
            "real_put_call_ratio = a user-supplied CBOE/exchange put-call series was "
            "found and used. vix_proxy = no free historical put/call series was "
            "obtainable, so ^VIX (yfinance) is used as a DOCUMENTED FEAR PROXY; this is "
            "NOT the put/call ratio and the result must be read as a proxy study."
        ),
        "real_pcr_available": source == "real_put_call_ratio",
        "cboe_fetch_probe": fetch_probe,   # null when a real PCR was used
        "params": {
            "start": START,
            "end": END,
            "target": TARGET,
            "extreme_quantile": EXTREME_QUANTILE,
            "min_trailing_days": MIN_TRAIL,
            "hold_days_tested": HOLD_DAYS,
            "cost_per_turnover": COST_PER_TURN,
            "n_rules_tested": n_rules,
        },
        "data_span": {
            "start": str(index[0].date()),
            "end": str(index[-1].date()),
            "n_rows": int(len(index)),
        },
        "fear_series_summary": {
            "name": str(fear.name),
            "min": _round(float(fear.min())),
            "median": _round(float(fear.median())),
            "max": _round(float(fear.max())),
            "insample_p90_threshold": _round(float(fear.quantile(EXTREME_QUANTILE))),
        },
        "trailing_threshold_rules": trailing_rules,
        "insample_threshold_rules_contrast_only": insample_rules,
        "best_trailing_rule_hold_days": best_hold,
        "best_trailing_rule_net_metrics": best["net_metrics"] if best else None,
        "spy_buyhold_metrics": buyhold,
        "caveats": (
            "PROXY LIMITATION: when signal_source='vix_proxy' this tests VIX (implied "
            "vol / option PRICE), not the put/call VOLUME ratio; they co-move with fear "
            "but are different, so this says little about whether the actual PCR rule "
            f"works. SNOOPING: {n_rules} rules (4 hold lengths x trailing/in-sample "
            "thresholds) were tested and the best reported; no multiple-comparison "
            "adjustment. The in-sample-threshold rules use look-ahead and are shown only "
            "for contrast. Contrarian 'buy fear' rules are heavily studied / largely "
            "arbitraged; treat weak edges as a likely null."
        ),
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        json.dump(results, f, indent=2, default=lambda o: None
                  if isinstance(o, float) and (math.isnan(o) or math.isinf(o)) else o)
    return results


if __name__ == "__main__":
    res = run()
    print(json.dumps(res, indent=2))
