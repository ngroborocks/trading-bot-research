"""
module_08_press_releases.py — press releases as a separate primary source.

STATUS: scaffold, BLOCKED on data (HANDOFF Open Blocker B3). A clean, separable,
*historical* press-release archive is not available for free:
  - Company IR pages expose only recent items (no deep 2020-2023 archive) and are JS-rendered.
  - PR Newswire / Business Wire historical archives are paid APIs.
  - Benzinga (via the Alpaca News API) aggregates PR-wire content into general news
    but does NOT tag the originating wire, so press releases can't be cleanly
    separated from news (every item's `source` is just 'benzinga').

Press-release *content* is in fact already captured elsewhere in this project:
  - EDGAR 8-K EX-99.1 exhibits ARE press releases -> module_01a / module_04 see them.
  - Benzinga aggregation -> module_09 (expanded multi-source news).

This module mirrors module_01a exactly (keyword sentiment + filing-frequency spike)
but reads a press-release cache. Drop a parquet at
data/news/press_releases/{ticker}.parquet with the standard news schema
(published_at, full_text, ...) and it runs immediately, comparable to 01a.
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _build_signal_table


def make_strategy(ticker, data, lookback_days=30, spike_threshold=1.5,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    cache = Path(f"data/news/press_releases/{ticker}.parquet")
    if not cache.exists():
        raise FileNotFoundError(
            f"No press-release cache at {cache} (Open Blocker B3 — no free historical "
            f"PR archive). Press-release content is captured via EDGAR EX-99.1 (01a) "
            f"and Benzinga aggregation (module_09).")

    releases = pd.read_parquet(cache)
    signals = _build_signal_table(releases, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
