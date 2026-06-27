"""
module_11_youtube.py — YouTube financial-video sentiment (momentum overlay).

DATA SOURCE
-----------
Sentiment derived from YouTube finance videos that mention {ticker}: per-video
title + description + (optionally) transcript, scored for bullish/bearish
language, aggregated to a daily mention-count and mean-sentiment series.

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
There is NO free historical record of YouTube finance-video sentiment for
2020-2023:
  - The YouTube Data API returns current/recent items and ranks by relevance,
    not a complete, time-faithful archive — you cannot enumerate "every finance
    video that mentioned NVDA on 2021-03-14" after the fact.
  - publishedAt timestamps survive, but the *corpus* you can retrieve today is
    biased (deleted/privated videos gone, relevance ranking shifts), so any
    "historical" daily series rebuilt now is survivorship-distorted, not the
    series a trader would have seen in real time.
  - Transcripts (captions) for old videos are incomplete and the search index
    is not a research-grade time series. No public free dump exists.

UNBLOCK PATH
------------
Collect FORWARD in real time: a daily job queries the YouTube Data API for
finance videos mentioning {ticker}, scores each (keyword and/or FinBERT on
title+description), and appends one row per video to a cache:
    data/news/youtube/{ticker}.parquet
with the standard news schema (published_at, full_text, [headline]). Once that
cache accumulates a real-time history, this module runs unchanged.

SIGNAL IT WOULD USE (momentum overlay)
--------------------------------------
Reuse the 01a trailing-window keyword logic, but as a MOMENTUM OVERLAY rather
than a risk-off filter: bullish YouTube chatter that COINCIDES with price
already trending up confirms momentum -> hold/stay long; weak or negative
chatter -> stand aside. Concretely, at each trading day combine
  (a) mean keyword sentiment over the trailing window (01a _keyword_score), and
  (b) price momentum (close today >= close `mom_lookback` days ago),
and only take the full position when sentiment is non-negative AND price
momentum is positive. No look-ahead: signals use only videos published strictly
before the current bar (01a's _build_signal_table guarantees this).
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table


def make_strategy(ticker, data, lookback_days=30, spike_threshold=1.5,
                  mom_lookback=20, initial_capital=100_000.0,
                  capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/youtube/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No YouTube sentiment cache at {cache} (BLOCKED — no free historical "
            f"YouTube finance-video sentiment for 2020-2023; the Data API gives a "
            f"survivorship-biased, relevance-ranked snapshot, not a time-faithful "
            f"archive). Unblock: collect forward in real time (daily YouTube Data "
            f"API query + per-video sentiment scoring) -> cache to {cache} with the "
            f"standard news schema (published_at, full_text), then this runs.")

    videos = pd.read_parquet(cache)
    signals = _build_signal_table(videos, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        sentiment = float(signals.loc[date, "kw_signal"]) if date in signals.index else 0.0
        # Momentum overlay: only ride the move when price is also trending up.
        closes = history["Close"]
        if len(closes) > mom_lookback:
            mom_up = float(closes.iloc[-1]) >= float(closes.iloc[-1 - mom_lookback])
        else:
            mom_up = False
        return full_position if (sentiment >= 0.0 and mom_up) else (
            0 if sentiment < -0.1 else neutral_position)

    return strategy
