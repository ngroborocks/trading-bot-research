"""
module_14_trends.py — Google Trends search-interest as a trading signal.

Question
--------
Does retail search interest in a company (Google web-search volume for
"<Name> stock") carry tradable information for the stock? We test BOTH
directions:
  * momentum  — rising search interest -> go long (attention drives flows up)
  * contrarian — rising search interest -> fade / flat (retail-attention top)

Data
----
Google Trends via pytrends (unofficial API, free, no key, heavily rate-limited
with HTTP 429s). Trends returns an index 0-100 scaled WITHIN each request's
window:
  * windows < ~9 months  -> daily granularity
  * windows ~9mo .. ~5yr -> WEEKLY granularity   <- what we want
  * windows > ~5yr       -> MONTHLY granularity (too coarse)

To get WEEKLY 2018-2023 data we therefore fetch two OVERLAPPING sub-5yr chunks
and stitch them: each chunk is independently 0-100 scaled, so we rescale the
later chunk onto the earlier chunk's level using the mean ratio over the shared
overlap window. The stitched weekly series is cached to
    data/news/trends/{TICKER}.parquet
so a successful fetch is reused and a 429 later does not lose work.

No-look-ahead alignment
-----------------------
Google Trends timestamps a weekly bucket at the START (Sunday) of that ISO week.
The full week's search volume is only KNOWN after that week CLOSES. So when
aligning the weekly series onto daily prices we:
  1. label each weekly value with its week-END (start + 6 days),
  2. shift by one more week (the value is only usable the week AFTER it closed),
  3. forward-fill onto the daily price index.
This guarantees the signal acting on day t uses only Trends data fully observed
strictly before t.

Backtest
--------
Each direction runs through the shared BacktestEngine (capital 100k,
commission 0.1%, slippage 0.05%) and is compared to buy & hold on the same
price series. Trends history starts 2018; the 2024+ hold-out is never touched.

HONESTY / CAVEATS
-----------------
* pytrends is an UNOFFICIAL scrape of Google Trends and is rate-limited (429).
  fetch_trends() retries with backoff and CACHES; if Google blocks the fetch
  the cache is empty and run() reports the blocker instead of inventing data.
* The 0-100 index is relative, not absolute volume; stitching across chunks
  introduces small scaling error at the seam.
* We test a handful of tickers x 2 directions x 2 signal rules — a small but
  non-zero multiple-comparison surface. Treat any positive result with caution.
"""

import json
import os
import time
import traceback

import numpy as np
import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

# Ticker -> Google search term (company-name based, as requested).
TICKERS = {
    "AAPL": "Apple stock",
    "GE":   "GE stock",
    "TSLA": "Tesla stock",
    "NVDA": "Nvidia stock",
}

START = "2018-01-01"
END = "2023-12-31"            # inclusive; hold-out (2024+) never used

# Two overlapping < 5yr chunks so each request returns WEEKLY granularity.
# Overlap window (2021-01-01..2021-06-30) is used to rescale chunk B onto A.
_CHUNK_A = ("2018-01-01", "2021-06-30")
_CHUNK_B = ("2021-01-01", "2023-12-31")
_OVERLAP = ("2021-01-01", "2021-06-30")

_GEO = "US"
_FETCH_RETRIES = 4
_FETCH_BACKOFF = 20          # seconds, grows linearly per retry

CAPITAL = 100_000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 30

# Momentum / contrarian signal rule: compare the latest usable weekly Trends
# value to its trailing N-week average. Rising = above the trailing mean.
ROLL_WEEKS = 8

_CACHE_DIR = os.path.join(
    os.environ.get("TRADING_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")),
    "news", "trends",
)
RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_14.json"
)


# ---------------------------------------------------------------------------
# Trends fetch + cache (real-time-ready scaffold; degrades to blocker on 429)
# ---------------------------------------------------------------------------

def _cache_path(ticker: str) -> str:
    os.makedirs(_CACHE_DIR, exist_ok=True)
    return os.path.join(_CACHE_DIR, f"{ticker.upper()}.parquet")


def _fetch_chunk(term: str, timeframe: str) -> pd.Series:
    """Fetch one weekly Trends chunk for `term`. Returns a Series indexed by week.

    Retries with linear backoff on any error (covers HTTP 429). Raises the last
    error if every attempt fails so the caller can report the blocker verbatim.
    """
    from pytrends.request import TrendReq  # imported lazily so the module loads without pytrends

    last_err = None
    for attempt in range(1, _FETCH_RETRIES + 1):
        try:
            pt = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
            pt.build_payload([term], cat=0, timeframe=timeframe, geo=_GEO, gprop="")
            df = pt.interest_over_time()
            if df.empty:
                raise RuntimeError(f"Trends returned empty frame for '{term}' {timeframe}")
            return df[term].astype(float)
        except Exception as e:  # noqa: BLE001 — we want to surface the exact message
            last_err = e
            if attempt < _FETCH_RETRIES:
                time.sleep(_FETCH_BACKOFF * attempt)
    raise last_err


def _stitch(a: pd.Series, b: pd.Series) -> pd.Series:
    """Stitch two overlapping weekly chunks, rescaling B onto A's level."""
    oa = a.loc[_OVERLAP[0]:_OVERLAP[1]]
    ob = b.loc[_OVERLAP[0]:_OVERLAP[1]]
    common = oa.index.intersection(ob.index)
    if len(common) >= 3 and ob.loc[common].mean() > 0:
        scale = oa.loc[common].mean() / ob.loc[common].mean()
    else:
        scale = 1.0
    b_scaled = b * scale
    # Prefer A up to the overlap end, B after.
    cut = pd.Timestamp(_OVERLAP[1])
    merged = pd.concat([a.loc[:cut], b_scaled.loc[cut + pd.Timedelta(days=1):]])
    merged = merged[~merged.index.duplicated(keep="first")].sort_index()
    return merged.rename("trends")


def fetch_trends(ticker: str, force_refresh: bool = False) -> pd.Series:
    """Fetch (or load cached) stitched WEEKLY Trends series for `ticker`, 2018-2023.

    Cached to data/news/trends/{TICKER}.parquet. On a fresh fetch it pulls two
    overlapping < 5yr chunks (each weekly) and stitches them. Real-time-ready:
    re-running pulls from cache instantly; a later 429 cannot wipe a good cache.

    Raises on fetch failure (e.g. HTTP 429) so run() can report the blocker.
    """
    term = TICKERS.get(ticker.upper(), f"{ticker} stock")
    path = _cache_path(ticker)
    if os.path.exists(path) and not force_refresh:
        s = pd.read_parquet(path)["trends"]
        s.index = pd.to_datetime(s.index)
        return s

    a = _fetch_chunk(term, f"{_CHUNK_A[0]} {_CHUNK_A[1]}")
    time.sleep(_FETCH_BACKOFF)  # be polite between chunks to dodge 429
    b = _fetch_chunk(term, f"{_CHUNK_B[0]} {_CHUNK_B[1]}")
    s = _stitch(a, b)
    s = s.loc[START:END]
    s.to_frame("trends").to_parquet(path)
    return s


# ---------------------------------------------------------------------------
# Alignment (no look-ahead)
# ---------------------------------------------------------------------------

def align_to_daily(weekly: pd.Series, daily_index: pd.DatetimeIndex) -> pd.DataFrame:
    """Map weekly Trends onto a daily price index with no look-ahead.

    Returns a DataFrame on `daily_index` with columns:
        trends      — the latest weekly value usable on that day
        trends_roll — trailing ROLL_WEEKS-week mean of `trends` (also lagged)
    A weekly value labelled at week-start W is only known after week W closes,
    and we use it from the FOLLOWING week onward (see module docstring).
    """
    weekly = weekly.sort_index()
    # Label each weekly bucket at its week-END, then push one full week forward
    # so it only becomes usable after that week has closed.
    usable_at = weekly.index + pd.Timedelta(days=6) + pd.Timedelta(weeks=1)
    lagged = pd.Series(weekly.values, index=usable_at, name="trends").sort_index()
    roll = lagged.rolling(ROLL_WEEKS, min_periods=ROLL_WEEKS).mean().rename("trends_roll")

    out = pd.DataFrame(index=daily_index)
    out["trends"] = lagged.reindex(daily_index, method="ffill")
    out["trends_roll"] = roll.reindex(daily_index, method="ffill")
    return out


# ---------------------------------------------------------------------------
# Strategies (long_term style: strategy_func(history, idx) -> target shares)
# ---------------------------------------------------------------------------

def make_strategy(aligned: pd.DataFrame, direction: str,
                  capital: float = CAPITAL, capital_fraction: float = 0.95):
    """Build a strategy_func for BacktestEngine.

    direction:
      "momentum"   — long when trends > trailing mean (rising attention), else flat
      "contrarian" — flat when trends > trailing mean (fade attention spikes),
                     long otherwise (low/declining attention)

    The signal at bar i reads `aligned` at the SAME date as history.index[-1];
    `aligned` is already lagged so this uses only fully-observed Trends weeks.
    """
    t = aligned["trends"]
    r = aligned["trends_roll"]

    def strategy(history: pd.DataFrame, idx: int):
        date = history.index[-1]
        if date not in t.index:
            return None
        tv, rv = t.loc[date], r.loc[date]
        if pd.isna(tv) or pd.isna(rv):
            return 0  # warmup / no usable signal yet -> flat
        rising = tv > rv
        if direction == "momentum":
            go_long = rising
        elif direction == "contrarian":
            go_long = not rising
        else:
            raise ValueError(f"unknown direction '{direction}'")
        if not go_long:
            return 0
        price = float(history["Close"].iloc[-1])
        return int((capital * capital_fraction) / price)

    return strategy


# ---------------------------------------------------------------------------
# Backtest helpers
# ---------------------------------------------------------------------------

def _buy_hold_metrics(data: pd.DataFrame) -> dict:
    def bh(history, idx):
        if idx == 0:
            return 0
        price = float(history["Close"].iloc[-1])
        return int((CAPITAL * 0.95) / price)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=COMMISSION, slippage=SLIPPAGE)
    eng.run(data, bh, warmup_periods=0)
    return eng.calculate_metrics()


def _run_one(ticker: str, weekly: pd.Series) -> dict:
    data = load(ticker)                      # 2024+ hold-out stripped by loader
    data = data[(data.index >= START) & (data.index <= END)]
    aligned = align_to_daily(weekly, data.index)

    out = {
        "ticker": ticker,
        "search_term": TICKERS.get(ticker.upper(), f"{ticker} stock"),
        "n_price_days": int(len(data)),
        "n_trends_weeks": int(weekly.loc[START:END].shape[0]),
        "trends_span": [str(weekly.index.min().date()), str(weekly.index.max().date())],
        "buy_hold": _buy_hold_metrics(data),
        "directions": {},
    }
    for direction in ("momentum", "contrarian"):
        eng = BacktestEngine(initial_capital=CAPITAL, commission=COMMISSION, slippage=SLIPPAGE)
        eng.run(data, make_strategy(aligned, direction), warmup_periods=WARMUP)
        m = eng.calculate_metrics()
        m["num_trades"] = len(eng.trades)
        out["directions"][direction] = m
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(force_refresh: bool = False) -> dict:
    """Fetch Trends, align, backtest both directions per ticker, write JSON.

    If the Trends fetch is blocked (HTTP 429 / network), the per-ticker result
    records the EXACT error and no backtest is fabricated.
    """
    per_ticker = []
    fetch_errors = {}
    for ticker in TICKERS:
        try:
            weekly = fetch_trends(ticker, force_refresh=force_refresh)
        except Exception as e:  # noqa: BLE001
            fetch_errors[ticker] = f"{type(e).__name__}: {e}"
            print(f"[trends] {ticker}: FETCH BLOCKED -> {fetch_errors[ticker]}")
            traceback.print_exc()
            continue
        per_ticker.append(_run_one(ticker, weekly))
        print(f"[trends] {ticker}: backtest done")

    data_obtained = len(per_ticker) > 0
    results = {
        "module": "module_14_trends",
        "description": "Google Trends search-interest signal (momentum vs contrarian).",
        "params": {
            "tickers": TICKERS,
            "start": START,
            "end": END,
            "trends_chunks": {"A": _CHUNK_A, "B": _CHUNK_B, "overlap": _OVERLAP},
            "geo": _GEO,
            "roll_weeks": ROLL_WEEKS,
            "warmup_days": WARMUP,
            "engine": {"capital": CAPITAL, "commission": COMMISSION, "slippage": SLIPPAGE},
        },
        "trends_data_obtained": data_obtained,
        "fetch_errors": fetch_errors,
        "results": per_ticker,
        "caveats": (
            "pytrends is an unofficial, rate-limited (HTTP 429) scrape of Google "
            "Trends; the 0-100 index is relative, and weekly chunks are stitched "
            "via overlap-rescaling (small seam error). Weekly Trends is lagged one "
            "full week past week-close before being forward-filled onto daily "
            "prices, so the signal uses only fully-observed weeks (no look-ahead). "
            "Small multiple-comparison surface (tickers x 2 directions); treat "
            "positive results cautiously. Trends history starts 2018; 2024+ "
            "hold-out untouched."
        ),
    }

    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2, default=lambda o: None
                  if isinstance(o, float) and (np.isnan(o) or np.isinf(o)) else o)
    return results


if __name__ == "__main__":
    res = run()
    print(json.dumps(res, indent=2, default=lambda o: None
                     if isinstance(o, float) and (np.isnan(o) or np.isinf(o)) else o))
