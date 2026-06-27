"""
module_23_failed_breakout.py — failed-breakout (bear-trap) reversal, intraday.

LONG / FLAT only (the BacktestEngine cannot short).

SIGNAL — failed BREAKDOWN (a.k.a. "bear trap"):
    A recent intraday support level is the trailing SUPPORT_WINDOW-bar low. Price
    "breaks down" when a bar's Low pierces BELOW that support, but then "reclaims"
    it by CLOSING back ABOVE the same level on that very bar. Sellers who shorted
    the breakdown are trapped -> a long-side reversal follows. We go LONG.

    entry condition (on bar i):
        Low[i]   <  support[i]      breakdown (pierced support intraday)
        Close[i] >  support[i]      reclaim   (closed back above support)
      where support[i] = rolling SUPPORT_WINDOW-bar MIN of Low, computed up to and
      INCLUDING the prior bar (support = Low.rolling(W).min().shift(1)), so the
      current bar's own low never defines the level it must reclaim.

    exit -> FLAT when EITHER:
        new lower low : Close[i] < support[i]   (reclaim failed; trap was real)
        end of day    : last RTH bar of the session  (no overnight holds)

THRESHOLDS (exact):
    SUPPORT_WINDOW = 30 bars   (~30 min on 1-min bars; the recent intraday floor)
    No percentage buffer on the pierce/reclaim — a strict Low<support<Close test.
    (A buffer was considered but adds a free parameter to tune; left strict so the
    result is honest rather than fitted.)

POSITION STATE: the long is HELD from the reclaim bar until an exit fires. This is
stateful, so the target array is built with a forward pass over the precomputed
boolean columns, then .shift(1)'d (enter/exit act on the NEXT bar -> no look-ahead).
Lookups are O(1) positional array reads (.loc is far too slow at ~390k bars).

LIMITATION (stated up front): the symmetric pattern — a failed breakOUT (price pops
above resistance then fails back below) — is a SHORT. The engine is long/flat only,
so that half of the edge is uncapturable here and is simply not traded.
"""

import numpy as np
import pandas as pd

SUPPORT_WINDOW = 30


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    low = data["Low"] if "Low" in data.columns else data["Close"]
    close = data["Close"]

    # Recent intraday support = trailing min low, up to and INCLUDING the prior bar.
    support = low.rolling(SUPPORT_WINDOW).min().shift(1)

    pierced = low < support          # broke below support intraday
    reclaimed = close > support      # closed back above support
    enter = (pierced & reclaimed).fillna(False).to_numpy()
    new_lower_low = (close < support).fillna(False).to_numpy()

    # End-of-day flag: last bar of each calendar session (force flat, no overnight).
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()
    eod = np.empty(len(day), dtype=bool)
    eod[-1] = True
    eod[:-1] = day[1:] != day[:-1]

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # Forward pass -> held position per bar (pre-shift). Stateful: enter, hold, exit.
    held = np.zeros(len(close), dtype=np.int64)
    in_pos = False
    for i in range(len(close)):
        if in_pos:
            if new_lower_low[i] or eod[i]:   # exit -> flat this bar
                in_pos = False
            else:
                held[i] = full_position
        if (not in_pos) and enter[i] and not eod[i]:  # don't enter on the EOD bar
            in_pos = True
            held[i] = full_position

    # .shift(1): act on the bar AFTER the signal bar (no look-ahead).
    target_arr = np.empty(len(held), dtype=np.int64)
    target_arr[0] = 0
    target_arr[1:] = held[:-1]

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
