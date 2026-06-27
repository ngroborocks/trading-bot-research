"""
module_31_sentiment_divergence.py — retail sentiment vs institutional flow; trade
with the institutions.

DATA SOURCE
-----------
Two streams that must be compared:
  - RETAIL sentiment: the combined retail-crowd signal (Reddit module_12 +
    StockTwits module_13), as a daily net bull/bear score.
  - INSTITUTIONAL flow: a daily institutional-positioning proxy from
    data/news/institutional/{ticker}.parquet — e.g. quarter-over-quarter 13F
    holdings change, or options open-interest skew (call vs put OI), forward-
    filled between report/quote dates.
Thesis: when RETAIL and INSTITUTIONS DIVERGE, trade WITH the institutions
(retail euphoric + institutions selling -> flat/short bias; retail fearful +
institutions accumulating -> long).

WHY THIS IS HISTORICALLY BLOCKED (no free 2020-2023 backtest)
------------------------------------------------------------
The RETAIL leg is blocked (Reddit's free archive died post-2023; StockTwits
history is PAID — see modules 12/13). The INSTITUTIONAL leg is also not cleanly
free historically:
  - 13F filings are quarterly, lagged ~45 days, and disclose only long US
    equity positions (no shorts/derivatives) — a coarse, delayed proxy.
  - Historical options open-interest time series are largely a PAID market-data
    product; free sources are spotty and not research-grade.
So a clean, aligned 2020-2023 retail-vs-institutional daily series cannot be
rebuilt for free.

UNBLOCK PATH
------------
Collect both legs FORWARD in real time -> caches:
    data/news/reddit/{ticker}.parquet        (PRAW, module_12)
    data/news/stocktwits/{ticker}.parquet    (symbol-stream poll, module_13)
    data/news/institutional/{ticker}.parquet (daily rows: published_at, and an
        inst_flow column in [-1, +1] = net institutional accumulation, e.g.
        normalized 13F QoQ change and/or call-minus-put OI skew, forward-filled)
Once all accumulate a real-time history, this module runs unchanged.

SIGNAL IT WOULD USE (divergence -> side with institutions)
----------------------------------------------------------
Per trading day: retail = trailing-window net bull/bear (01a keyword sentiment
on Reddit+StockTwits text); inst = trailing institutional flow in [-1, +1].
Divergence = sign(retail) != sign(inst) AND both above a magnitude threshold.
On a divergence, follow INST: inst > 0 -> long (neutral_position); inst < 0 ->
flat (0). When they AGREE or neither is decisive, hold the neutral position. No
look-ahead: retail window uses only posts before the bar; inst flow is the most
recent value strictly before the bar (already lag-faithful for 13F).
"""

import pandas as pd
from pathlib import Path

from modules.strategies.long_term.module_01a_edgar_algo import _keyword_score


def _retail_net(reddit: pd.DataFrame, stwits: pd.DataFrame, trading_index, lookback_days):
    """Trailing-window mean keyword sentiment over combined Reddit+StockTwits
    text, in [-1, 1]. No look-ahead: only posts strictly before each date."""
    frames = [f for f in (reddit, stwits) if not f.empty]
    if not frames:
        return pd.Series(0.0, index=trading_index)
    df = pd.concat(frames, ignore_index=True).copy()
    df["published_at"] = pd.to_datetime(df["published_at"])
    df["kw"] = df.get("full_text", pd.Series([""] * len(df))).fillna("").apply(_keyword_score)
    df = df.sort_values("published_at")
    out = []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        recent = df[(df["published_at"] < date) & (df["published_at"] >= window_start)]
        out.append(float(recent["kw"].mean()) if not recent.empty else 0.0)
    return pd.Series(out, index=trading_index)


def _inst_flow(inst: pd.DataFrame, trading_index):
    """Most recent institutional-flow value strictly before each date (forward-
    fill of as-of-known reports). Expects columns published_at, inst_flow."""
    if inst.empty or "inst_flow" not in inst.columns:
        return pd.Series(0.0, index=trading_index)
    inst = inst.copy()
    inst["published_at"] = pd.to_datetime(inst["published_at"])
    inst = inst.sort_values("published_at")
    out = []
    for date in trading_index:
        known = inst[inst["published_at"] < date]
        out.append(float(known["inst_flow"].iloc[-1]) if not known.empty else 0.0)
    return pd.Series(out, index=trading_index)


def make_strategy(ticker, data, lookback_days=21, threshold=0.1,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    caches = {
        "reddit": Path(f"data/news/reddit/{ticker}.parquet"),
        "stocktwits": Path(f"data/news/stocktwits/{ticker}.parquet"),
        "institutional": Path(f"data/news/institutional/{ticker}.parquet"),
    }
    missing = [str(p) for p in caches.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing divergence caches {missing} (BLOCKED — the retail leg has no "
            f"free history [Reddit archive dead post-2023, StockTwits history PAID] "
            f"and the institutional leg is coarse/PAID [13F is quarterly + ~45-day "
            f"lagged and long-only; historical options OI is a paid product]). "
            f"Unblock: collect both legs forward in real time -> "
            f"data/news/{{reddit,stocktwits,institutional}}/{ticker}.parquet "
            f"(institutional rows: published_at, inst_flow in [-1,+1]), then this "
            f"runs.")

    retail = _retail_net(pd.read_parquet(caches["reddit"]),
                         pd.read_parquet(caches["stocktwits"]),
                         data.index, lookback_days)
    inst = _inst_flow(pd.read_parquet(caches["institutional"]), data.index)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        r = float(retail.loc[date]) if date in retail.index else 0.0
        i = float(inst.loc[date]) if date in inst.index else 0.0
        decisive = abs(r) > threshold and abs(i) > threshold
        diverge = decisive and (r > 0) != (i > 0)
        if diverge:
            # Trade WITH institutions, against the retail crowd.
            return neutral_position if i > 0 else 0
        return neutral_position   # agree / indecisive -> hold default

    return strategy
