"""
module_42_round_number.py — round-number magnetism (intraday, LONG/FLAT only).

HYPOTHESIS
    Round price levels (those ending in 0 or 5 — $150, $155, $160 …) act as
    psychological magnets: when price is sitting just BELOW a round level and is
    ticking up, it tends to get "pulled" the last little distance up to the level.
    We try to ride that final pull.

GRID (round levels), scaled to the stock's price decade
    A fixed $5 grid is meaningful for a ~$150 stock but absurd for a $15 stock
    (steps too wide) or a $1500 stock (steps too tight). So the grid STEP is
    scaled by the price's order of magnitude:

        step = 5 * 10 ** (floor(log10(price)) - 2)

    -> ~$15 stock : step $0.50   (levels 14.5, 15.0, 15.5 …)
    -> ~$150 stock: step $5.00   (levels 145, 150, 155 …)
    -> ~$400 stock: step $5.00   (levels 395, 400, 405 …)
    -> ~$1500     : step $50     (levels 1450, 1500, 1550 …)

    This keeps roughly 20 round levels spanning each price decade, so a step is
    always a "round 0-or-5" number proportional to the stock. The step is computed
    PER BAR from that bar's close (cheap, and adapts as a name trends across decades).

ENTRY (go LONG) — all three on bar i:
    1. price is just BELOW the nearest round level above it:
            0 < (level_above - close) / level_above <= BAND_PCT
       i.e. within BAND_PCT of the level, approaching from below.
    2. price is moving UP:  close[i] > close[i-1].
    3. not the last RTH bar of the session (never open into the close).

EXIT -> FLAT when ANY of:
    - MAGNET REACHED : high[i] >= target_level   (the pull completed — take it).
    - REVERSAL       : close[i] < close[i-1]      (upward push stalled/rolled over).
    - DROPPED OUT    : close[i] < target_level * (1 - EXIT_BAND_PCT)
                       (price fell well back below the band — thesis invalidated).
    - END OF DAY     : last RTH bar of the session (no overnight holds).

    target_level is captured at entry and held for the life of the trade.

THRESHOLDS (exact)
    BAND_PCT      = 0.0015   (0.15%) — how far below a round level still counts as
                              "just below it". On a $150 stock that is ~$0.22.
    EXIT_BAND_PCT = 0.0015   (0.15%) — symmetric drop-out band below the level.
    No buffer is tuned per ticker; one global band keeps the result honest.

ENGINE NOTE: LONG/FLAT only. The symmetric short setup (price just ABOVE a round
level, ticking down, magnet pulls it DOWN to the level) is a SHORT and cannot be
expressed here — only the long half of the edge is traded.

NO LOOK-AHEAD: the held-position array is built with a forward state machine over
columns known at bar i, then .shift(1)'d so the engine acts one bar late. The
high[i] >= level exit uses bar i's high, but because the whole target is shifted
by one bar the fill happens on bar i+1, so no future information is used at fill.
Lookups are O(1) positional array reads (.loc is far too slow at ~390k bars).
"""

import numpy as np
import pandas as pd

BAND_PCT = 0.0015        # 0.15% — "just below" the round level (entry band)
EXIT_BAND_PCT = 0.0015   # 0.15% — drop-out band below the level (exit)


def _grid_step(price: np.ndarray) -> np.ndarray:
    """Round-number grid step (multiples of 5) scaled to each price's decade.

    step = 5 * 10**(floor(log10(price)) - 2).  Vectorised, safe for price <= 0.
    e.g. $15 -> $0.50, $150 -> $5, $400 -> $5, $1500 -> $50.
    """
    p = np.where(price > 0, price, np.nan)
    step = 5.0 * np.power(10.0, np.floor(np.log10(p)) - 2.0)
    return step


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"].to_numpy(dtype=float)
    high = (data["High"] if "High" in data.columns else data["Close"]).to_numpy(dtype=float)

    n = len(close)

    # Per-bar round grid: step, and the nearest round level strictly ABOVE close.
    step = _grid_step(close)                              # $ spacing of round levels
    level_above = np.ceil(close / step) * step           # nearest round level above
    # ceil can land exactly on close (price already on a level) -> push to next level
    on_level = np.isclose(level_above, close)
    level_above = np.where(on_level, level_above + step, level_above)

    dist_frac = (level_above - close) / level_above      # fractional gap up to level
    moving_up = np.empty(n, dtype=bool)
    moving_up[0] = False
    moving_up[1:] = close[1:] > close[:-1]

    reversal = np.empty(n, dtype=bool)
    reversal[0] = False
    reversal[1:] = close[1:] < close[:-1]

    # End-of-day flag: last bar of each calendar session (force flat, no overnight).
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()
    eod = np.empty(n, dtype=bool)
    eod[-1] = True
    eod[:-1] = day[1:] != day[:-1]

    # Entry candidate: just below a round level, approaching from below, moving up,
    # and not the EOD bar.
    just_below = (dist_frac > 0) & (dist_frac <= BAND_PCT)
    enter = just_below & moving_up & ~eod

    first_price = float(close[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # Forward pass -> held position per bar (pre-shift). Stateful: enter, hold, exit.
    held = np.zeros(n, dtype=np.int64)
    in_pos = False
    target_level = 0.0
    for i in range(n):
        if in_pos:
            reached = high[i] >= target_level
            dropped = close[i] < target_level * (1.0 - EXIT_BAND_PCT)
            if reached or reversal[i] or dropped or eod[i]:
                in_pos = False            # exit -> flat this bar
            else:
                held[i] = full_position
        if (not in_pos) and enter[i]:
            in_pos = True
            target_level = level_above[i]  # the round level we expect to be pulled to
            held[i] = full_position

    # .shift(1): act on the bar AFTER the signal bar (no look-ahead).
    target_arr = np.empty(n, dtype=np.int64)
    target_arr[0] = 0
    target_arr[1:] = held[:-1]

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
