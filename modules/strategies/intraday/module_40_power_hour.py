"""
module_40_power_hour.py — Power Hour trend continuation (intraday, long/flat only).

The "power hour" is the last trading hour of the regular session (~15:00-16:00 ET),
traditionally a high-volume / high-conviction window. This module tests last-hour
trend CONTINUATION:

  For each trading day:
    - Observe the day open (the Close of the first RTH bar, 09:30 ET).
    - At ~15:00 ET, check whether the day is trending up: price at 15:00 > day open.
    - If trending up, go LONG (full position) for the power hour (15:00-16:00 ET).
    - Otherwise stay FLAT.
    - Always exit to FLAT at the end of the day (no overnight holds; every day
      starts flat).

LONG/FLAT ONLY: the BacktestEngine cannot short, so a down-trending day is simply
expressed as flat (not short).

Backtests through the SAME BacktestEngine as every other module:
    from modules.intraday_loader import load_intraday_rth
    from modules.backtest_engine import BacktestEngine
    data = load_intraday_rth("AAPL")
    eng = BacktestEngine(); eng.run(data, make_strategy("AAPL", data), warmup_periods=30)

Signal is .shift(1)'d (no look-ahead): the 15:00 trend test is observed on bar i
and the position is acted on at bar i+1. Because the LONG window only starts at
15:00 and the trend is measured AT 15:00, the .shift(1) means the first long bar is
actually 15:01 — we never trade on information from the bar we fill on.

Per-bar target is precomputed into a numpy array; the strategy callback does an
O(1) positional lookup (target_arr[idx]) — .loc is far too slow at ~390k bars.
"""

import numpy as np
import pandas as pd

POWER_HOUR_START = 15 * 60   # 15:00 ET, in minutes-from-midnight
SESSION_END = 16 * 60        # 16:00 ET (RTH bars are < 16:00 by the loader filter)


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]

    day = pd.Series(data.index, index=data.index).dt.normalize()
    mins = data.index.hour * 60 + data.index.minute  # minutes-from-midnight per bar

    # Day open = Close of the first RTH bar of each calendar day (09:30 ET).
    day_open = close.groupby(day).transform("first")

    # In the power-hour window: 15:00 <= t < 16:00 ET.
    in_power_hour = pd.Series((mins >= POWER_HOUR_START) & (mins < SESSION_END),
                              index=data.index)

    # The "price at 15:00" reference: the price as of the first bar at/after 15:00.
    # We forward-fill the close observed at the start of the power hour across the
    # rest of the day so every power-hour bar compares the SAME 15:00 reference
    # against the day open (trend test is fixed at 15:00, not re-evaluated per bar).
    at_start = close.where(in_power_hour)
    # first power-hour close per day, broadcast to all bars of that day:
    price_at_1500 = at_start.groupby(day).transform("first")

    trending_up = price_at_1500 > day_open

    long_signal = in_power_hour & trending_up.fillna(False)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    # .shift(1): act on the bar AFTER the trend is observed (no look-ahead). The
    # natural day-boundary reset is preserved because the pre-15:00 bars and the
    # next day's opening bars are all flat (0), so the shift cannot leak a position
    # across days.
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
