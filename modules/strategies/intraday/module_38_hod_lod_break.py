"""
module_38_hod_lod_break.py — High/Low-of-Day Breakout (intraday, long/flat only).

Pure intraday momentum signal. For each trading day we track the running
high-of-day (HOD) and low-of-day (LOD) as the session unfolds:
  - Go LONG (full position) when price makes a NEW HOD, i.e. the close breaks
    ABOVE the prior intraday high (the highest level seen earlier today).
  - Exit to FLAT when price breaks BELOW the LOD (the lowest level seen earlier
    today), or at the end of the day (no overnight holds — every day starts flat).
  - No trading in the first 15 bars of each day (09:30-09:44 ET): the range must
    form before a break means anything.

LONG/FLAT ONLY: the BacktestEngine cannot short, so the bearish case (break
below the LOD) is expressed simply as flat, not short.

The HOD/LOD compared against on bar i are the running extremes over bars
STRICTLY BEFORE i within the same day (a .shift(1) of the running cummax/cummin),
so "close > prior HOD" is a genuine new high relative to information already
available, not a tautological "close == today's cummax".

Backtests through the SAME BacktestEngine as every other module:
    from modules.intraday_loader import load_intraday_rth
    from modules.backtest_engine import BacktestEngine
    data = load_intraday_rth("AAPL")
    eng = BacktestEngine(); eng.run(data, make_strategy("AAPL", data), warmup_periods=30)

Signal is .shift(1)'d (no look-ahead): the break is observed on bar i and acted
on at bar i+1. Combined with the 15-bar floor we never trade on information from
the bar we fill on, nor before the opening range is set.

Per-bar target is precomputed into a numpy array; the strategy callback does an
O(1) positional lookup (target_arr[idx]) — .loc is far too slow at ~390k bars.
"""

import numpy as np
import pandas as pd

RANGE_BARS = 15  # first 15 one-minute bars = 09:30-09:44 ET, no trading


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]
    high = data["High"] if "High" in data.columns else close
    low = data["Low"] if "Low" in data.columns else close

    day = pd.Series(data.index, index=data.index).dt.normalize()
    # Position of each bar within its trading day (0 = first bar = 09:30).
    bar_of_day = data.groupby(day).cumcount()

    # Running HOD/LOD over bars STRICTLY BEFORE the current bar, within the day.
    # cummax/cummin give the inclusive running extreme; groupby-shift(1) drops the
    # current bar so the comparison "close > prior_hod" is a true new-high test.
    prior_hod = high.groupby(day).cummax().groupby(day).shift(1)
    prior_lod = low.groupby(day).cummin().groupby(day).shift(1)

    # Only act once the opening range has formed (>= RANGE_BARS bars elapsed today)
    # AND a prior extreme actually exists (NaN on the very first bar of each day).
    active = (bar_of_day >= RANGE_BARS) & prior_hod.notna() & prior_lod.notna()

    broke_up = active & (close > prior_hod)    # new high-of-day
    broke_down = active & (close < prior_lod)  # new low-of-day

    # Walk each day forward: long after the first new-HOD, flat after a new-LOD,
    # flat again at the next day's open. State machine over per-bar break flags.
    n = len(data)
    long_flag = np.zeros(n, dtype=bool)
    bu = broke_up.to_numpy()
    bd = broke_down.to_numpy()
    day_arr = day.to_numpy()

    long = False
    prev_day = None
    for i in range(n):
        d = day_arr[i]
        if d != prev_day:        # new trading day -> start flat
            long = False
            prev_day = d
        if long:
            if bd[i]:            # new low-of-day -> exit to flat for rest of day
                long = False
        else:
            if bu[i]:            # new high-of-day -> go long
                long = True
        long_flag[i] = long

    long_signal = pd.Series(long_flag, index=data.index)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    # .shift(1): act on the bar AFTER the break is observed (no look-ahead).
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
