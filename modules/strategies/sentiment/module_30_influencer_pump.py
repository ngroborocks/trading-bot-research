"""
module_30_influencer_pump.py — CONTRARIAN: fade an influencer mention-volume spike.

DATA SOURCE
-----------
Finance-influencer (Instagram / TikTok) mention-volume for {ticker}
(module_17 cache). The thesis: a spike in influencer mentions marks LATE retail
FOMO — by the time creators are pushing a name to a mass audience, the move is
mature -> contrarian fade.

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
Same blocker as module_17: neither Instagram nor TikTok offers a free historical
content-search API, captions sit inside short-form video, posts get deleted, and
no public archive exists — so no free, time-faithful 2020-2023 influencer
mention-volume series can be rebuilt.

UNBLOCK PATH
------------
Collect FORWARD in real time -> data/news/influencer/{ticker}.parquet
(standard news schema; same cache module_17 fills: monitor a curated creator
set, detect {ticker} mentions, score captions). Once a real-time history
accumulates, this module runs unchanged.

SIGNAL IT WOULD USE (contrarian mention-spike fade)
---------------------------------------------------
Build a daily influencer mention count over a trailing window, z-score it vs the
ticker's OWN expanding baseline shifted by one period (no look-ahead). When the
z-score exceeds `spike_z` (a mention-volume spike = late retail FOMO) -> FADE:
go flat (0). Otherwise hold the neutral position. Contrarian exit overlay, not a
short. This is the deliberate inverse of treating attention as bullish; the
plain (non-contrarian) version lives in module_17. No look-ahead: the window and
baseline use only data strictly before the current bar.
"""

import pandas as pd
from pathlib import Path

from modules.strategies.sentiment.module_29_crowd_capitulation import _daily_counts, _expanding_z


def make_strategy(ticker, data, lookback_days=14, spike_z=1.5,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/influencer/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No influencer (IG/TikTok) cache at {cache} (BLOCKED — neither "
            f"Instagram nor TikTok offers a free historical content-search API and "
            f"no public archive exists, so no free 2020-2023 influencer "
            f"mention-volume series can be rebuilt). Unblock: collect forward in "
            f"real time (monitor a curated creator set, detect {ticker} mentions) "
            f"-> cache to {cache} (standard news schema; same cache module_17 "
            f"fills), then this runs.")

    posts = pd.read_parquet(cache)
    mentions = _daily_counts(posts, data.index, lookback_days)
    z = _expanding_z(mentions)
    spike = z > spike_z   # influencer mention-volume spike = late retail FOMO

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        is_spike = bool(spike.loc[date]) if date in spike.index else False
        return 0 if is_spike else neutral_position   # contrarian: fade the FOMO spike

    return strategy
