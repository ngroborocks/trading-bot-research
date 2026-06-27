"""
module_13_stocktwits.py — StockTwits bull/bear ratio.

DATA SOURCE
-----------
StockTwits messages are self-tagged by their authors as "Bullish" or "Bearish".
The signal is the daily BULL/BEAR RATIO per ticker (share of tagged messages
that are bullish), plus message volume.

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
There is no free historical StockTwits feed:
  - The public StockTwits API exposes only the most recent ~30 messages per
    symbol and is heavily rate-limited; you cannot page back to 2020-2023.
  - Full historical message streams and the official sentiment series are a PAID
    enterprise data product (StockTwits / market-data vendors). No free bulk
    archive of the historical bull/bear tags exists.
  - So a clean, time-faithful 2020-2023 daily bull/bear-ratio series cannot be
    rebuilt for free after the fact.

UNBLOCK PATH
------------
Collect FORWARD in real time: a frequent job polls the StockTwits symbol stream,
keeps each message's author-supplied Bullish/Bearish tag and timestamp, and
appends rows to:
    data/news/stocktwits/{ticker}.parquet
with the standard news schema plus a `sentiment_tag` column ("bullish"/"bearish"/
"" for untagged). Once a real-time history accumulates, this module runs.

SIGNAL IT WOULD USE (bull/bear ratio)
-------------------------------------
Per trading day, over the trailing window count tagged-bullish vs tagged-bearish
messages (using the authors' own tags, NOT a model) and form
    net = (bull - bear) / (bull + bear)   in [-1, +1].
Risk-off when the crowd turns net-bearish:
    net < -0.1  -> flat;  else -> hold.
If the author tags are absent (untagged messages only), fall back to the 01a
keyword sentiment on the message text. No look-ahead: only messages timestamped
strictly before the current bar are counted.
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _keyword_score


def _build_signal_table(msgs: pd.DataFrame, trading_index, lookback_days):
    """Daily net bull/bear ratio in [-1, 1] from author tags, with a keyword
    fallback for untagged messages. No look-ahead: only msgs published strictly
    before each date are used."""
    if msgs.empty:
        return pd.DataFrame({"net": 0.0, "composite": 0.0}, index=trading_index)

    msgs = msgs.copy()
    msgs["published_at"] = pd.to_datetime(msgs["published_at"])
    has_tag = "sentiment_tag" in msgs.columns
    if has_tag:
        msgs["tag"] = msgs["sentiment_tag"].fillna("").str.lower()
    msgs["kw"] = msgs.get("full_text", pd.Series([""] * len(msgs))).fillna("").apply(_keyword_score)
    msgs = msgs.sort_values("published_at")

    nets = []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        recent = msgs[(msgs["published_at"] < date) & (msgs["published_at"] >= window_start)]
        if recent.empty:
            nets.append(0.0)
            continue
        bull = bear = 0
        if has_tag:
            bull = int((recent["tag"] == "bullish").sum())
            bear = int((recent["tag"] == "bearish").sum())
        if bull + bear > 0:
            nets.append((bull - bear) / (bull + bear))
        else:  # untagged-only: fall back to keyword sentiment of the text
            nets.append(float(recent["kw"].mean()))

    sig = pd.DataFrame({"net": nets}, index=trading_index)
    sig["composite"] = sig["net"]
    return sig


def make_strategy(ticker, data, lookback_days=30,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/stocktwits/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No StockTwits cache at {cache} (BLOCKED — the public StockTwits API "
            f"returns only the latest ~30 messages per symbol; full historical "
            f"bull/bear streams are a PAID product, so no free 2020-2023 bull/bear "
            f"series exists). Unblock: collect forward in real time (poll the symbol "
            f"stream, keep each author's Bullish/Bearish tag + timestamp) -> cache to "
            f"{cache} with the standard news schema plus a sentiment_tag column, then "
            f"this runs.")

    msgs = pd.read_parquet(cache)
    signals = _build_signal_table(msgs, data.index, lookback_days)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
