"""
module_29_crowd_capitulation.py — CONTRARIAN: fade a synchronized crowd peak.

DATA SOURCE
-----------
Three retail-crowd series, jointly: Reddit mention-volume (module_12 cache),
StockTwits message/bull volume (module_13 cache), and Google Trends search
interest for {ticker} (data/news/trends/{ticker}.parquet). The thesis: when
Reddit + StockTwits + Trends ALL peak at the same time, the crowd is maximally
crowded into the name -> contrarian fade (exit / go flat).

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
Two of the three inputs have no free historical record:
  - Reddit: Pushshift's free archive died after the 2023 API change; the
    official API returns only recent items (see module_12).
  - StockTwits: the public API returns only the latest ~30 messages; full
    history is a PAID product (see module_13).
  - Google Trends is RELATIVE and re-normalized per query window, so even it is
    not a clean absolute level you can stitch across years for free.
So a synchronized 2020-2023 daily crowd-peak series cannot be rebuilt for free.

UNBLOCK PATH
------------
Collect all three FORWARD in real time -> caches:
    data/news/reddit/{ticker}.parquet      (PRAW, see module_12)
    data/news/stocktwits/{ticker}.parquet  (symbol-stream poll, see module_13)
    data/news/trends/{ticker}.parquet      (daily pytrends pull; columns
                                            published_at, trends_value)
Once all three accumulate a real-time history, this module runs unchanged.

SIGNAL IT WOULD USE (contrarian synchronized-peak fade)
-------------------------------------------------------
For each source, build a daily activity count over a trailing window (Reddit
post count, StockTwits message count, Trends value), z-score each vs its OWN
expanding baseline shifted by one period (no look-ahead), and define a
synchronized peak as ALL three z-scores exceeding `peak_z` on the same day.
On a synchronized peak -> FADE: go flat (0). Otherwise hold the neutral
position. This is a contrarian exit overlay, not a short. No look-ahead: every
window uses only data strictly before the current bar.
"""

import numpy as np
import pandas as pd
from pathlib import Path


def _daily_counts(df: pd.DataFrame, trading_index, lookback_days, value_col=None):
    """Trailing-window activity per trading day. If value_col is given, use the
    mean of that column (e.g. Google Trends value); else count rows (mentions).
    No look-ahead: only rows published strictly before each date are used."""
    if df.empty:
        return pd.Series(0.0, index=trading_index)
    df = df.copy()
    df["published_at"] = pd.to_datetime(df["published_at"])
    df = df.sort_values("published_at")
    out = []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        recent = df[(df["published_at"] < date) & (df["published_at"] >= window_start)]
        if value_col and value_col in recent.columns and not recent.empty:
            out.append(float(recent[value_col].mean()))
        else:
            out.append(float(len(recent)))
    return pd.Series(out, index=trading_index)


def _expanding_z(series: pd.Series) -> pd.Series:
    """Z-score vs an expanding baseline shifted by one period (today excluded)."""
    shifted = series.shift(1)
    mean = shifted.expanding().mean().fillna(0)
    std = shifted.expanding().std().fillna(1).replace(0, 1)
    return (series - mean) / std


def make_strategy(ticker, data, lookback_days=14, peak_z=1.5,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    caches = {
        "reddit": Path(f"data/news/reddit/{ticker}.parquet"),
        "stocktwits": Path(f"data/news/stocktwits/{ticker}.parquet"),
        "trends": Path(f"data/news/trends/{ticker}.parquet"),
    }
    missing = [str(p) for p in caches.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing crowd caches {missing} (BLOCKED — Reddit's free historical "
            f"archive is dead post-2023, StockTwits history is PAID, and Google "
            f"Trends is relative/re-normalized, so no free synchronized 2020-2023 "
            f"crowd-peak series exists). Unblock: collect all three forward in real "
            f"time -> data/news/{{reddit,stocktwits,trends}}/{ticker}.parquet "
            f"(standard news schema; trends has a trends_value column), then this "
            f"runs.")

    reddit = _daily_counts(pd.read_parquet(caches["reddit"]), data.index, lookback_days)
    stwits = _daily_counts(pd.read_parquet(caches["stocktwits"]), data.index, lookback_days)
    trends = _daily_counts(pd.read_parquet(caches["trends"]), data.index, lookback_days,
                           value_col="trends_value")

    z_reddit = _expanding_z(reddit)
    z_stwits = _expanding_z(stwits)
    z_trends = _expanding_z(trends)
    # Synchronized peak = ALL three crowd gauges spiking on the same day.
    synchronized_peak = (z_reddit > peak_z) & (z_stwits > peak_z) & (z_trends > peak_z)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        peak = bool(synchronized_peak.loc[date]) if date in synchronized_peak.index else False
        return 0 if peak else neutral_position   # contrarian: fade the crowd peak

    return strategy
