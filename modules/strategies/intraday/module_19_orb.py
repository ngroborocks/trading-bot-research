"""
module_19_orb.py — Opening Range Breakout (intraday, long/flat only).

Classic intraday day-trading signal. For each trading day:
  - The "opening range" (OR) is the high/low of the first 15 one-minute bars
    (09:30-09:44 ET). The OR is only fully known after the 15th bar, so no
    position is taken before 09:45.
  - Go LONG (full position) once price breaks ABOVE the OR high.
  - Exit to FLAT if price subsequently breaks BELOW the OR low, or at the
    end of the day (no overnight holds — every day starts flat).

LONG/FLAT ONLY: the BacktestEngine cannot short, so the bearish case (break
below OR low) is expressed simply as flat, not short.

Backtests through the SAME BacktestEngine as every other module:
    from modules.intraday_loader import load_intraday_rth
    from modules.backtest_engine import BacktestEngine
    data = load_intraday_rth("AAPL")
    eng = BacktestEngine(); eng.run(data, make_strategy("AAPL", data), warmup_periods=30)

Signal is .shift(1)'d (no look-ahead): the breakout is observed on bar i and
acted on at bar i+1's open/close. Combined with the 09:45 floor this means we
never trade on information from the bar we fill on, nor before the OR is set.

Per-bar target is precomputed into a numpy array; the strategy callback does an
O(1) positional lookup (target_arr[idx]) — .loc is far too slow at ~390k bars.
"""

import numpy as np
import pandas as pd

OR_BARS = 15  # first 15 one-minute bars = 09:30-09:44 ET


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]
    high = data["High"] if "High" in data.columns else close
    low = data["Low"] if "Low" in data.columns else close

    day = pd.Series(data.index, index=data.index).dt.normalize()
    # Position of each bar within its trading day (0 = first bar = 09:30).
    bar_of_day = data.groupby(day).cumcount()

    # Opening range = high/low over the first OR_BARS bars of each day.
    in_or = bar_of_day < OR_BARS
    or_high = high.where(in_or).groupby(day).cummax().groupby(day).ffill()
    or_low = low.where(in_or).groupby(day).cummin().groupby(day).ffill()

    # Only act once the OR is fully formed (bar index >= OR_BARS, i.e. >= 09:45).
    or_set = bar_of_day >= OR_BARS

    broke_up = or_set & (close > or_high)
    broke_down = or_set & (close < or_low)

    # Walk each day forward: long after the first up-break, flat after a
    # down-break, flat again at the next day's open. Vectorised per day via a
    # state machine expressed with cumulative flags.
    #   - long_state: have we seen an up-break yet today and not since broken down?
    # We compute, per day, the running "ever broke up" and reset long to flat once
    # a down-break occurs after going long.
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
            if bd[i]:            # break below OR low -> exit to flat for rest of day
                long = False
        else:
            if bu[i]:            # break above OR high -> go long
                long = True
        long_flag[i] = long

    long_signal = pd.Series(long_flag, index=data.index)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    # .shift(1): act on the bar AFTER the breakout is observed (no look-ahead).
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
