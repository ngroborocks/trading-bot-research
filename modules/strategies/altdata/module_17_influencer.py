"""
module_17_influencer.py — Instagram / TikTok finance-influencer mention volume.

DATA SOURCE
-----------
Daily count of finance-influencer posts/Reels/TikToks (a curated creator set)
that mention {ticker} — a "mention-volume" series — plus mean bullish/bearish
sentiment of the captions.

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
There is no free historical sentiment series for Instagram or TikTok:
  - Neither platform offers a free research API for historical content search;
    the Graph API / TikTok API are gated, app-review'd, and do NOT let you
    enumerate "every finance post mentioning TSLA in 2021" after the fact.
  - Captions live inside short-form video/images (often no searchable text),
    posts get deleted, and there is no public archive — so any 2020-2023 daily
    mention-volume series rebuilt now is incomplete and survivorship-biased.
  - No free bulk dump of historical IG/TikTok finance-influencer content exists.

UNBLOCK PATH
------------
Collect FORWARD in real time: a daily job monitors a curated set of finance
creators (via the official APIs where access is granted, or compliant
collection), detects {ticker} mentions, scores caption sentiment, and appends
rows to:
    data/news/influencer/{ticker}.parquet
with the standard news schema (published_at, full_text, [headline]). Once a
real-time history accumulates, this module runs unchanged.

SIGNAL IT WOULD USE (mention-volume spike)
------------------------------------------
Reuse the 01a composite: the filing-frequency-spike detector becomes an
INFLUENCER MENTION-VOLUME-spike detector (a surge in creator mentions, z-scored
vs the ticker's own expanding baseline) plus caption keyword sentiment. Here a
mention surge is treated cautiously / risk-off (heavy influencer attention often
marks late-cycle retail interest) — the explicitly CONTRARIAN fade of that same
surge lives in module_30. No look-ahead: 01a's _build_signal_table uses only
posts published strictly before the current bar and a one-period-shifted
expanding baseline.
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table


def make_strategy(ticker, data, lookback_days=30, spike_threshold=2.0,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/influencer/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No influencer (IG/TikTok) cache at {cache} (BLOCKED — neither "
            f"Instagram nor TikTok offers a free historical content-search API, "
            f"and no public archive exists, so no free 2020-2023 mention-volume "
            f"series can be rebuilt). Unblock: collect forward in real time "
            f"(monitor a curated creator set, detect {ticker} mentions + score "
            f"caption sentiment) -> cache to {cache} with the standard news schema "
            f"(published_at, full_text), then this runs.")

    posts = pd.read_parquet(cache)
    signals = _build_signal_table(posts, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
