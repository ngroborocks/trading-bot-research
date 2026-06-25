"""
module_06_intraday_news.py — intraday news-sentiment overlay.

HONEST DATA LIMITATION: our cached news (GDELT/NYT, AAPL-only) carries only
~daily-resolution timestamps. So this is a *daily news sentiment signal sampled
at 1-minute frequency*, NOT a true second-level news-reaction strategy. Genuine
intraday news trading needs a timestamped real-time feed (Alpaca News /
Benzinga) — that is module_10 (Phase B3).

Signal: combine FinBERT sentiment of GDELT+NYT articles into a daily mean
(reusing the module_03 caches). At each minute bar, use the most recent daily
sentiment from a STRICTLY EARLIER day (1-day lag = no look-ahead):
    sentiment >= -0.1  -> long (full)      (neutral/positive news -> invested)
    sentiment <  -0.1  -> flat             (clearly negative news -> risk-off)
Days with no news default to long (stay invested). Because the signal only
changes ~daily, trade count stays low (unlike module_05).

AAPL-only (GDELT/NYT cached for AAPL only).
"""

import numpy as np
import pandas as pd
from pathlib import Path

SENT_SOURCES = ("gdelt", "nyt")


def _daily_sentiment(ticker: str) -> pd.Series:
    """Mean daily FinBERT news sentiment from module_03 caches. Index = naive date."""
    frames = []
    for src in SENT_SOURCES:
        p = Path(f"data/news/{src}/{ticker}_finbert03.parquet")
        if p.exists():
            frames.append(pd.read_parquet(p))
    if not frames:
        return pd.Series(dtype=float)
    df = pd.concat(frames, ignore_index=True)
    df["published_at"] = pd.to_datetime(df["published_at"], utc=True).dt.tz_localize(None)
    df["day"] = df["published_at"].dt.normalize()
    return df.groupby("day")["score"].mean().sort_index()


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    daily = _daily_sentiment(ticker)
    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    if daily.empty:
        target_arr = np.full(len(data), full_position)
    else:
        # map each bar's calendar day to the most recent STRICTLY earlier news day
        bar_days = pd.DatetimeIndex(data.index).normalize()
        sent_days = daily.index
        # searchsorted 'left': index of first sent_day >= bar_day; -1 -> last day < bar_day
        pos = np.searchsorted(sent_days.values, bar_days.values, side="left") - 1
        sent = np.where(pos >= 0, daily.values[np.clip(pos, 0, len(daily) - 1)], 0.0)
        sent = np.where(pos >= 0, sent, 0.0)        # before any news -> neutral (0)
        target_arr = np.where(sent < -0.1, 0, full_position).astype(int)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
