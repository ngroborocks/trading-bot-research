"""
module_21_flag.py — intraday BULL-FLAG continuation (long/flat, day-trading).

Pattern (classic bull flag = "pole" then "flag" then breakout continuation):

  1. POLE   — a strong, fast advance. We require the trailing POLE_BARS-bar return
              to exceed POLE_RET (a steep up-leg).
  2. FLAG   — a shallow, low-range consolidation/pullback right after the pole.
              Over the most recent FLAG_BARS bars we require:
                * the bar-to-bar range (flag height) to be SMALL relative to the
                  pole: flag_range / pole_height <= FLAG_RANGE_FRAC, and
                * the flag to drift sideways/down, not extend the rally:
                  the flag's net move is non-positive-ish (close <= flag start),
                  i.e. it is a pause, not a new pole.
  3. BREAKOUT — go LONG when price closes above the flag high (the consolidation
              top). This is the continuation trigger.
  4. EXIT    — go FLAT on a close below the flag low (pattern failed / breakdown),
              after a max hold of HOLD_BARS bars, or at end-of-day (no overnight).

Exact thresholds (documented, tunable in one place):
    POLE_BARS        = 20      # ~20 min up-leg
    POLE_RET         = 0.005   # pole must be > +0.5% over those 20 bars
    FLAG_BARS        = 15      # ~15 min consolidation window
    FLAG_RANGE_FRAC  = 0.75    # flag height <= 75% of pole height
    HOLD_BARS        = 30      # max ~30 min in a trade before forced flat
LONG/FLAT only.

Threshold note: the prompt's illustrative pole (>1.5% over ~20 one-minute bars,
flag range <= 50% of pole) is extremely rare on 1-min bars for large caps — it
fires only 1-7 times across 4 years (AAPL=1, GE=7, SPY=1), a statistically
meaningless sample. These were chosen purely on SAMPLE ADEQUACY (trade-frequency
sweep, NOT returns) to get a usable count while still requiring a genuine fast
up-leg and a real consolidation (flag range no wider than 3/4 of the pole). Even
so the strict bull-flag pattern stays rare (tens of trades over 4 years).

No look-ahead:
  Detection is STATEFUL (enter on breakout, hold until exit). We compute a per-bar
  position-state array in ONE forward pass where bar i only ever reads data[:i+1],
  then .shift(1) the resulting target so the engine acts on the *previous* bar's
  decision (you can only trade the breakout on the NEXT bar's open/close). The
  engine receives the position via O(1) positional array lookup (idx-based), the
  same pattern as module_05 — .loc is far too slow at ~390k intraday bars.

Sessions are respected: the pole/flag windows never span a day boundary, and every
position is closed flat at the last bar of each RTH day (EOD exit).
"""

import numpy as np
import pandas as pd

# --- pattern thresholds -----------------------------------------------------
POLE_BARS = 20          # length of the pole look-back (bars)
POLE_RET = 0.005        # required pole return (> +0.5% over POLE_BARS)
FLAG_BARS = 15          # length of the flag consolidation window (bars)
FLAG_RANGE_FRAC = 0.75  # flag height must be <= 75% of the pole height
HOLD_BARS = 30          # max bars held before a forced flat exit
# ---------------------------------------------------------------------------


def _build_position_state(data: pd.DataFrame) -> np.ndarray:
    """One forward pass -> per-bar desired position state (1 = long, 0 = flat).

    Bar i only reads bars <= i, so this is causal (the later .shift(1) in
    make_strategy adds the standard one-bar execution delay -> no look-ahead).
    """
    high = data["High"].to_numpy(dtype=float)
    low = data["Low"].to_numpy(dtype=float)
    close = data["Close"].to_numpy(dtype=float)
    n = len(close)

    # Day id per bar so windows / EOD never cross a session boundary.
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()

    state = np.zeros(n, dtype=np.int64)

    in_pos = False
    flag_low = 0.0          # exit-on-breakdown level of the active flag
    bars_held = 0

    need = POLE_BARS + FLAG_BARS   # bars of history required before any detection

    for i in range(n):
        # EOD: force flat on the last bar of the session (no overnight hold).
        is_last_of_day = (i == n - 1) or (day[i + 1] != day[i])

        if in_pos:
            bars_held += 1
            breakdown = close[i] < flag_low
            timed_out = bars_held >= HOLD_BARS
            if breakdown or timed_out or is_last_of_day:
                in_pos = False
                state[i] = 0
            else:
                state[i] = 1
            continue

        # --- flat: look for a fresh bull flag, but never enter on the last bar ---
        if is_last_of_day or i < need:
            state[i] = 0
            continue

        # Bar i is the candidate BREAKOUT bar. The flag is the FLAG_BARS bars that
        # PRECEDE it [flag_start .. i-1]; the pole is the POLE_BARS bars before that.
        # Measuring the flag on bars strictly before i is what makes "tight flag"
        # and "breakout above the flag" compatible (the breakout bar itself extends
        # the range, so it must be excluded from the consolidation window).
        flag_end = i - 1                          # last bar of the flag window
        flag_start = flag_end - FLAG_BARS + 1     # first bar of the flag window
        pole_start = flag_start - POLE_BARS       # first bar of the pole window
        if day[pole_start] != day[i]:             # window crosses sessions -> skip
            state[i] = 0
            continue

        pole_lo = close[pole_start]
        pole_top = close[flag_start - 1]          # close at the top of the pole
        pole_ret = pole_top / pole_lo - 1.0
        pole_height = pole_top - pole_lo

        # FLAG window = [flag_start .. flag_end]  (excludes the breakout bar i)
        fh = high[flag_start:flag_end + 1]
        fl = low[flag_start:flag_end + 1]
        flag_high = float(fh.max())
        flag_low_lvl = float(fl.min())
        flag_range = flag_high - flag_low_lvl

        strong_pole = pole_ret > POLE_RET and pole_height > 0
        tight_flag = flag_range <= FLAG_RANGE_FRAC * pole_height
        # A flag is a pause, not a new leg up: it should drift sideways/down, so the
        # flag's close should not extend above the pole top.
        is_pause = close[flag_end] <= pole_top
        breakout = close[i] > flag_high           # close clears the consolidation top

        if strong_pole and tight_flag and is_pause and breakout:
            in_pos = True
            bars_held = 0
            flag_low = flag_low_lvl
            state[i] = 1
        else:
            state[i] = 0

    return state


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]

    state = _build_position_state(data)        # 1 = long, 0 = flat (causal)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    target = (pd.Series(state, index=data.index) * full_position) \
        .shift(1).fillna(0).astype(int)        # one-bar delay -> no look-ahead
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
