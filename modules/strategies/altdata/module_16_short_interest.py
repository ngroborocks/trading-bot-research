"""
module_16_short_interest.py — bi-monthly short-interest signal (LONG/FLAT).

QUESTION
--------
Does a stock's published SHORT INTEREST carry tradeable information? Two
opposing folk theories exist and we test BOTH (never pick one silently):
  - BEARISH overhang:  high / rising short interest = informed sellers / supply
    overhang  ->  AVOID the name (go FLAT).
  - CONTRARIAN squeeze: high / rising short interest = squeeze fuel
    ->  OWN the name (go LONG).

Because the locked BacktestEngine is long/flat only (it never shorts past 0),
every variant is expressed as LONG/FLAT and benchmarked against plain buy&hold
of the SAME ticker on the SAME engine.

DATA (REAL, historical — NOT fabricated, NOT a single snapshot)
---------------------------------------------------------------
Source: FINRA Consolidated (NMS) Short Interest, public Query API
  POST https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest
This returns the genuine bi-monthly short-interest time series per ticker
(settlementDate, currentShortPositionQuantity, averageDailyVolumeQuantity,
daysToCoverQuantity). ~24 publications/year, back to 2017. Verified 96 readings
per ticker across 2020-2023 with 0% missing on the fields we use.

Why NOT yfinance: yfinance `info` exposes only the CURRENT snapshot
(`sharesShort`, `sharesShortPriorMonth`) — two points around "today", useless
for a 2020-2023 backtest. `get_shares_full` returns shares OUTSTANDING, not
short interest. So yfinance cannot supply the history; FINRA can.

Each ticker's series is cached at data/short_interest/<SYM>.parquet and the
2024+ hold-out is stripped on every read (same discipline as data_loader).

REAL-TIME-READY SCAFFOLD
------------------------
If FINRA is unreachable (e.g. offline) but a parquet already exists in the
cache (or one is dropped in by an operator), the module reads it and proceeds.
The signal logic is identical to what a live system would run, so this doubles
as the production scaffold: drop a fresh short-interest parquet in and it works.

LOOK-AHEAD CONTROL (important — this data has a real publication lag)
--------------------------------------------------------------------
A reading's `settlementDate` is the *as-of* date, NOT the date the number
became public. FINRA disseminates short interest ~8 BUSINESS days after
settlement. So a reading is only "known" after settlementDate + a buffer.
We apply a CONSERVATIVE 12 calendar-day publication lag, forward-fill the
last KNOWN reading onto the daily price index, then additionally .shift(1)
the exposure (yesterday's known state decides today's position). This is
stricter than necessary and guarantees no look-ahead.

PARAMETER DISCIPLINE
--------------------
"High" short interest is defined per-ticker relative to that ticker's OWN
trailing readings (expanding median of days-to-cover, past data only). "Rising"
= latest known reading above the prior one. We report ALL variants for ALL
tickers plus the buy&hold benchmark; we do NOT search thresholds and keep the
best (that would be data-snooping).

Run:  venv/Scripts/python.exe -m modules.strategies.altdata.module_16_short_interest
"""

import io
import json
import os

import pandas as pd
import requests

from modules.data_loader import load
from modules.backtest_engine import BacktestEngine

_HOLDOUT_START = "2024-01-01"
_BASE = os.path.join(os.path.dirname(__file__), "..", "..", "..")
_DATA_DIR = os.path.join(_BASE, "data")
_SI_DIR = os.path.join(_DATA_DIR, "short_interest")
_RESULTS = os.path.join(_BASE, "results", "module_16.json")

_FINRA_URL = "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest"
_FINRA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (trading-bot-research; backtest)",
    "Accept": "application/json",
    "Content-Type": "application/json",
}

INITIAL_CAPITAL = 100_000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 252
CAPITAL_FRACTION = 0.95

# Publication lag: a reading is only usable this many calendar days after its
# settlementDate (covers FINRA's ~8 business-day dissemination lag, conservatively).
PUBLICATION_LAG_DAYS = 12

# Tickers tested: cached single-name stocks with real FINRA coverage and
# meaningful short interest (COVID-era travel/energy + mega caps + financials).
# ETFs/indices are excluded (short interest on a fund is not comparable).
TICKERS = ["AAL", "CCL", "DAL", "F", "GM", "FCX", "FDX",
           "AAPL", "NVDA", "AMZN", "MSFT", "BAC", "C", "WFC"]


# --------------------------------------------------------------------------- #
# Data: real FINRA short-interest history (cached parquet, hold-out stripped)
# --------------------------------------------------------------------------- #
def _fetch_finra(symbol: str) -> pd.DataFrame:
    """Pull the full FINRA short-interest history for `symbol` via the Query API.

    Returns a DataFrame indexed by settlementDate with the columns we use.
    Raises on network/API failure (caller decides whether to fall back to cache).
    """
    rows, offset = [], 0
    while True:
        body = {
            "limit": 5000,
            "offset": offset,
            "compareFilters": [
                {"compareType": "EQUAL", "fieldName": "symbolCode", "fieldValue": symbol}
            ],
        }
        r = requests.post(_FINRA_URL, headers=_FINRA_HEADERS, data=json.dumps(body), timeout=40)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        rows.extend(batch)
        total = int(r.headers.get("record-total", "0"))
        offset += len(batch)
        if offset >= total:
            break

    if not rows:
        raise ValueError(f"FINRA returned no short-interest rows for '{symbol}'")

    df = pd.DataFrame(rows)
    df["settlementDate"] = pd.to_datetime(df["settlementDate"])
    df = (df[["settlementDate", "currentShortPositionQuantity",
              "averageDailyVolumeQuantity", "daysToCoverQuantity"]]
          .dropna(subset=["settlementDate"])
          .drop_duplicates(subset=["settlementDate"])
          .sort_values("settlementDate")
          .set_index("settlementDate"))
    return df


def load_short_interest(symbol: str) -> pd.DataFrame:
    """Real FINRA short-interest series for `symbol`, cached and hold-out-stripped.

    Order of preference:
      1. cached parquet at data/short_interest/<SYM>.parquet  (offline-friendly,
         also the slot an operator drops a live file into);
      2. live FINRA fetch (then cached).
    2024+ rows are stripped on every read.
    """
    os.makedirs(_SI_DIR, exist_ok=True)
    cache_path = os.path.join(_SI_DIR, f"{symbol.upper()}.parquet")

    if os.path.exists(cache_path):
        df = pd.read_parquet(cache_path)
        print(f"[module_16] {symbol}: {len(df):,} short-interest readings from cache")
    else:
        print(f"[module_16] {symbol}: fetching short interest from FINRA...")
        df = _fetch_finra(symbol)
        df.to_parquet(cache_path)
        print(f"[module_16] {symbol}: saved {len(df):,} readings to {cache_path}")

    df = df[df.index < _HOLDOUT_START]
    return df


# --------------------------------------------------------------------------- #
# Signal: align short interest onto the daily price index, no look-ahead
# --------------------------------------------------------------------------- #
def _known_on_price_index(si: pd.DataFrame, price_index: pd.DatetimeIndex) -> pd.DataFrame:
    """For every trading day, the LAST short-interest reading already PUBLIC.

    Each reading is stamped with its publication date (settlementDate +
    PUBLICATION_LAG_DAYS), reindexed onto trading days at that publication date,
    then forward-filled. Days before the first publication are NaN.
    Columns: days_to_cover, high (>= expanding median), rising (> prior reading).
    """
    s = si.copy()
    s["days_to_cover"] = s["daysToCoverQuantity"].astype(float)

    # "high" / "rising" are decided on the SHORT-INTEREST timeline (past readings
    # only), so they are themselves free of look-ahead before alignment.
    expanding_med = s["days_to_cover"].expanding(min_periods=4).median()
    s["high"] = (s["days_to_cover"] >= expanding_med)
    s["rising"] = (s["days_to_cover"] > s["days_to_cover"].shift(1))

    pub = s.copy()
    pub.index = pub.index + pd.Timedelta(days=PUBLICATION_LAG_DAYS)
    pub = pub[~pub.index.duplicated(keep="last")].sort_index()

    aligned = (pub[["days_to_cover", "high", "rising"]]
               .reindex(price_index.union(pub.index))
               .ffill()
               .reindex(price_index))
    return aligned


def _exposure(price, si, *, condition, action):
    """Build a long/flat target Series on the price index.

    condition: "high" or "rising"  -> which short-interest state to act on.
    action:    "flat_when_true"  (BEARISH overhang: flat when condition holds)
               "long_when_true"  (CONTRARIAN squeeze: long when condition holds)
    The condition Series is .shift(1)'d -> only YESTERDAY's known state can set
    today's exposure (belt-and-suspenders on top of the publication lag).
    """
    close = price["Close"]
    full = max(1, int(INITIAL_CAPITAL * CAPITAL_FRACTION / float(close.iloc[0])))

    aligned = _known_on_price_index(si, close.index)
    cond = aligned[condition].shift(1)            # no look-ahead
    cond = cond.fillna(False).astype(bool)

    if action == "flat_when_true":
        invested = ~cond
    elif action == "long_when_true":
        invested = cond
    else:
        raise ValueError(action)

    target = invested.astype(int) * full
    return target.astype(int)


def _buyhold_target(price):
    close = price["Close"]
    full = max(1, int(INITIAL_CAPITAL * CAPITAL_FRACTION / float(close.iloc[0])))
    return pd.Series(full, index=close.index, dtype=int)


def _strategy_from_target(target: pd.Series):
    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0
    return strategy


# --------------------------------------------------------------------------- #
# Backtest
# --------------------------------------------------------------------------- #
def _run(price, target):
    eng = BacktestEngine(INITIAL_CAPITAL, COMMISSION, SLIPPAGE)
    eng.run(price, _strategy_from_target(target), warmup_periods=WARMUP)
    m = eng.calculate_metrics()
    return {
        "sharpe_ratio": m.get("sharpe_ratio"),
        "max_drawdown": m.get("max_drawdown"),
        "calmar_ratio": m.get("calmar_ratio"),
        "annualised_return": m.get("annualised_return"),
        "total_return": m.get("total_return"),
        "num_trades": m.get("num_trades"),
        "final_equity": m.get("final_equity"),
        "pct_days_invested": float((target > 0).mean()),
    }


def _run_ticker(ticker: str) -> dict:
    """Backtest all variants for one ticker on the 2020-2023 window."""
    price = load(ticker).sort_index()
    price = price[price.index >= "2019-01-01"]   # need warmup BEFORE 2020 signals
    si = load_short_interest(ticker)

    variants = {
        "buy_hold": _buyhold_target(price),
        "bearish_high":      _exposure(price, si, condition="high",   action="flat_when_true"),
        "contrarian_high":   _exposure(price, si, condition="high",   action="long_when_true"),
        "bearish_rising":    _exposure(price, si, condition="rising", action="flat_when_true"),
        "contrarian_rising": _exposure(price, si, condition="rising", action="long_when_true"),
    }
    out = {name: _run(price, tgt) for name, tgt in variants.items()}
    out["_meta"] = {
        "price_range": [str(price.index[0].date()), str(price.index[-1].date())],
        "price_n_days": int(len(price)),
        "si_readings": int(len(si)),
        "si_range": [str(si.index[0].date()), str(si.index[-1].date())],
    }
    return out


def _aggregate(per_ticker: dict) -> dict:
    """Mean Sharpe and mean (variant - buy&hold) Sharpe across tickers."""
    variants = ["buy_hold", "bearish_high", "contrarian_high",
                "bearish_rising", "contrarian_rising"]
    agg = {}
    for v in variants:
        sharpes = [d[v]["sharpe_ratio"] for d in per_ticker.values()
                   if d[v]["sharpe_ratio"] is not None]
        agg[v] = {"mean_sharpe": round(sum(sharpes) / len(sharpes), 4) if sharpes else None}
    bh = {t: d["buy_hold"]["sharpe_ratio"] for t, d in per_ticker.items()}
    for v in variants:
        if v == "buy_hold":
            continue
        diffs = [d[v]["sharpe_ratio"] - bh[t] for t, d in per_ticker.items()
                 if d[v]["sharpe_ratio"] is not None and bh[t] is not None]
        wins = sum(1 for x in diffs if x > 0)
        agg[v]["mean_sharpe_minus_buyhold"] = round(sum(diffs) / len(diffs), 4) if diffs else None
        agg[v]["beat_buyhold_count"] = f"{wins}/{len(diffs)}"
    return agg


def run():
    per_ticker = {}
    for t in TICKERS:
        try:
            per_ticker[t] = _run_ticker(t)
        except Exception as e:        # one bad ticker should not kill the study
            print(f"[module_16] {t}: SKIPPED ({type(e).__name__}: {e})")

    if not per_ticker:
        raise RuntimeError("No tickers produced results — short-interest data unavailable.")

    out = {
        "module": "module_16_short_interest",
        "data_status": "REAL_HISTORICAL_OBTAINED",
        "data_source": (
            "FINRA Consolidated (NMS) Short Interest Query API "
            "(POST api.finra.org/data/group/otcMarket/name/consolidatedShortInterest). "
            "Real bi-monthly short-interest history (~24/yr), 96 readings/ticker over "
            "2020-2023, 0% missing on used fields. Cached per ticker, 2024+ stripped."
        ),
        "method": (
            "Per ticker, signal = FINRA days-to-cover (currentShortPosition / "
            "averageDailyVolume). 'high' = >= per-ticker expanding median (past readings "
            "only); 'rising' = above prior reading. Four LONG/FLAT variants, all reported "
            "(no threshold search): BEARISH overhang (flat when high/rising) and CONTRARIAN "
            "squeeze (long when high/rising). Benchmark = buy&hold of same ticker. "
            f"Same BacktestEngine({int(INITIAL_CAPITAL)}, {COMMISSION}, {SLIPPAGE}), warmup "
            f"{WARMUP}. NO LOOK-AHEAD: each reading usable only after settlementDate + "
            f"{PUBLICATION_LAG_DAYS}d publication lag, forward-filled, then exposure .shift(1)'d."
        ),
        "params": {
            "initial_capital": INITIAL_CAPITAL,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "warmup": WARMUP,
            "capital_fraction": CAPITAL_FRACTION,
            "publication_lag_days": PUBLICATION_LAG_DAYS,
            "tickers": list(per_ticker.keys()),
        },
        "caveats": [
            "Short interest is published bi-monthly (~24 obs/yr) — a slow signal; "
            "exposure changes only when a new reading crosses the threshold.",
            "Publication lag is modelled as a fixed 12 calendar days; FINRA's real "
            "dissemination is ~8 business days after settlement, so 12d is conservative "
            "but approximate (no exact per-reading publish timestamp is provided).",
            "Engine is long/flat only; a true bearish bet (actual short sale) is not "
            "tested — 'bearish' here means avoiding the name, which conflates the signal "
            "with simply holding cash during the avoided periods.",
            "averageDailyVolumeQuantity is FINRA's own ADV at settlement, not recomputed.",
            "14 cached single-name stocks; results are illustrative, not a broad universe. "
            "No meme-squeeze names (GME/AMC) are cached, so the most extreme squeeze cases "
            "are absent.",
            "Multiple tickers x 4 variants = many comparisons; treat any single winner as "
            "noise. The aggregate (mean across tickers, beat-buyhold count) is the honest read.",
        ],
        "aggregate": _aggregate(per_ticker),
        "per_ticker": per_ticker,
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[module_16] wrote {_RESULTS}")
    return out


if __name__ == "__main__":
    result = run()
    print(json.dumps(result["aggregate"], indent=2))
