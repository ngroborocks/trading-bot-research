"""
module_12_reddit.py — Reddit r/wallstreetbets + r/stocks mention-volume + sentiment.

DATA SOURCE
-----------
Daily count of Reddit posts/comments in r/wallstreetbets and r/stocks that
mention {ticker} (a "mention-volume" series), plus mean bullish/bearish
sentiment of those posts.

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
The free historical record is dead:
  - Pushshift — the canonical free archive of historical Reddit posts/comments —
    lost its public/API access after Reddit's 2023 API policy change; the open
    bulk dumps are no longer maintained or freely queryable for arbitrary
    tickers/date ranges.
  - The official Reddit API only returns recent items (and is now paid/rate-
    limited for bulk historical pulls); you cannot enumerate "every WSB comment
    that mentioned GME on 2021-01-27" through it after the fact.
  - Reconstructing a clean, de-duplicated, time-faithful 2020-2023 daily
    mention-volume + sentiment series for free is therefore not possible.

UNBLOCK PATH
------------
Collect FORWARD in real time: a daily job pulls new r/wallstreetbets + r/stocks
posts/comments via the Reddit API (PRAW), filters to mentions of {ticker},
scores sentiment, and appends rows to:
    data/news/reddit/{ticker}.parquet
with the standard news schema (published_at, full_text, [headline]). Once a
real-time history accumulates, this module runs unchanged.

SIGNAL IT WOULD USE (mention-volume spike + sentiment)
------------------------------------------------------
Reuse the 01a composite directly: the filing-frequency-spike detector becomes a
MENTION-VOLUME-spike detector (a sudden surge in Reddit chatter, z-scored vs the
ticker's own expanding baseline), combined with mean keyword sentiment of the
recent posts. A volume spike with negative sentiment -> flat (risk-off); a
volume spike with positive sentiment is treated cautiously (neutral, not extra
long — crowd surges are noisy and explored contrarianly in module_29). No
look-ahead: 01a's _build_signal_table uses only posts published strictly before
the current bar and an expanding baseline shifted by one period.
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table


def make_strategy(ticker, data, lookback_days=30, spike_threshold=2.0,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/reddit/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No Reddit sentiment cache at {cache} (BLOCKED — Pushshift's free "
            f"historical archive is dead post-2023 API change and the official "
            f"Reddit API only returns recent items, so no free 2020-2023 "
            f"mention-volume/sentiment series exists). Unblock: collect forward in "
            f"real time (daily PRAW pull of r/wallstreetbets + r/stocks mentions + "
            f"sentiment scoring) -> cache to {cache} with the standard news schema "
            f"(published_at, full_text), then this runs.")

    posts = pd.read_parquet(cache)
    signals = _build_signal_table(posts, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        # composite = kw_sentiment + freq_signal; a -1 mention-volume spike with
        # negative sentiment drives composite below -0.1 -> exit.
        return 0 if composite < -0.1 else neutral_position

    return strategy
