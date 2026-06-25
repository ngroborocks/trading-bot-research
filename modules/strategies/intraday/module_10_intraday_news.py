"""
module_10_intraday_news.py — TRUE intraday news strategy (timestamped Benzinga).

Unlike module_06 (daily-resolution GDELT/NYT), Benzinga news carries second-level
timestamps, so the position can react within minutes of a headline. This is the
module_06 limitation, fixed.

Signal: FinBERT sentiment of Benzinga AAPL news (reuses the module_09 score cache
data/news/benzinga/AAPL_finbert03.parquet). At each minute bar, take the mean
sentiment of news in the trailing 4 hours that is STRICTLY EARLIER than the bar
(no look-ahead):
    recent mean >= -0.1  (or no recent news) -> long (full)
    recent mean <  -0.1                       -> flat (negative-news risk-off)
Position changes only when the trailing-news sentiment crosses the threshold, so
trade count stays low (survives transaction costs, unlike module_05).

Timezone: Benzinga timestamps are UTC; intraday bars are ET. News is converted to
tz-naive ET to align. AAPL-only (Benzinga AAPL cache).
"""

import numpy as np
import pandas as pd
from pathlib import Path

WINDOW_MIN = 240   # trailing 4 hours of news


def _news_scores_et(ticker: str) -> pd.DataFrame:
    """FinBERT-scored Benzinga news, timestamps as tz-naive US/Eastern. Cols: ts, score."""
    p = Path(f"data/news/benzinga/{ticker}_finbert03.parquet")
    if not p.exists():
        raise FileNotFoundError(f"{p} missing — run run_module_09.py to score Benzinga news.")
    df = pd.read_parquet(p)
    ts = pd.to_datetime(df["published_at"])           # tz-naive UTC
    ts = ts.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    out = pd.DataFrame({"ts": ts, "score": df["score"].astype(float)}).sort_values("ts")
    return out.reset_index(drop=True)


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    news = _news_scores_et(ticker)
    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    ts_arr = news["ts"].to_numpy()
    cum = np.concatenate([[0.0], np.cumsum(news["score"].to_numpy())])
    bar_ts = pd.DatetimeIndex(data.index).to_numpy()
    window = np.timedelta64(WINDOW_MIN, "m")

    hi = np.searchsorted(ts_arr, bar_ts, side="left")          # news strictly before the bar
    lo = np.searchsorted(ts_arr, bar_ts - window, side="left")
    cnt = hi - lo
    ssum = cum[hi] - cum[lo]
    sent = np.where(cnt > 0, ssum / np.maximum(cnt, 1), 0.0)   # no recent news -> neutral (0)
    target_arr = np.where(sent < -0.1, 0, full_position).astype(int)

    def strategy(history, idx):
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
