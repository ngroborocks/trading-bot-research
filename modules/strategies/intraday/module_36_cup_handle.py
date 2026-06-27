"""
module_36_cup_handle.py — intraday Cup-and-Handle breakout.

LONG / FLAT only (the BacktestEngine cannot short; there is no bearish leg here
anyway — the pattern is a long continuation setup).

PATTERN (classic O'Neil cup-and-handle, adapted to 1-min bars):

    1. LEFT RIM   : a prior local high  (the "lip" of the cup).
    2. CUP        : price declines from the rim by more than CUP_DEPTH_MIN, carves
                    a rounded bottom, then RECOVERS back up near the left rim
                    (right rim within RIM_TOL of the left rim) over a base of
                    CUP_MIN..CUP_MAX bars. The bottom must be reasonably central
                    (a U-shape), not a one-sided V or a straight drop.
    3. HANDLE     : a short, SHALLOW pullback off the right rim lasting
                    HANDLE_MIN..HANDLE_MAX bars, retracing no more than
                    HANDLE_DEPTH_MAX of the cup's height (a deep "handle" is just
                    a second leg down, not a handle).
    4. BREAKOUT   : go LONG when price closes ABOVE the handle high (the highest
                    high inside the handle window).

    EXIT -> FLAT when EITHER:
        - Close BELOW the handle low (the breakout failed / handle support lost), OR
        - end of the RTH session (no overnight holds).

THRESHOLDS (exact, fixed — not tuned per ticker):
    CUP_MIN          = 60     bars  (cup base lower bound, ~1h on 1-min)
    CUP_MAX          = 120    bars  (cup base upper bound, ~2h on 1-min)
    CUP_DEPTH_MIN    = 0.010  (>1% decline from the left rim to the cup bottom)
    CUP_DEPTH_MAX    = 0.060  (reject washout crashes that aren't cups)
    RIM_TOL          = 0.004  (right rim must be within 0.4% of the left rim)
    BOTTOM_CENTRAL   = 0.25   (cup bottom must sit in the middle 50% of the base —
                              its position fraction in [0.25, 0.75] -> a U, not a V)
    HANDLE_MIN       = 10     bars
    HANDLE_MAX       = 20     bars
    HANDLE_DEPTH_MAX = 0.40   (handle pullback <= 40% of the cup height)
    BREAK_BUFFER     = 0.0    (strict close-above; no tuned buffer -> honest result)

DETECTION METHOD (no look-ahead):
    At each candidate bar t we treat t as the FIRST bar AFTER the handle (the would-be
    breakout bar) and look strictly BACKWARD:
        handle = bars [t-H .. t-1]                       (H in HANDLE_MIN..HANDLE_MAX)
        cup    = bars [t-H-C .. t-H-1]                   (C in CUP_MIN..CUP_MAX)
    All highs/lows/bottoms are read from this past-only window, so the entry test
    uses only information available at bar t. Entry/exit booleans are then .shift(1)'d
    via a forward state pass (act on the bar AFTER the signal) so the engine never
    trades on the signal bar itself.

    Because three windows (cup length, handle length, plus rim/depth tolerances) must
    all line up, a STRICT cup-and-handle is RARE on 1-min bars — expect a SMALL number
    of trades per ticker. That is inherent to the pattern, not a bug; the sample is
    small and the result should be read as suggestive, not statistically strong.

PERFORMANCE: ~390k bars per ticker, and for every candidate bar we must search a
range of handle lengths. A naive python double loop over all bars x all handle/cup
combinations is far too slow, so the cup/handle geometry is precomputed with vectorised
rolling reductions (rolling max/min/argmin over High/Low), and the per-bar scan only
does O(HANDLE_MAX - HANDLE_MIN) cheap array reads. Lookups in the strategy closure are
O(1) positional reads of a prebuilt target array.
"""

import numpy as np
import pandas as pd

CUP_MIN = 60
CUP_MAX = 120
CUP_DEPTH_MIN = 0.010
CUP_DEPTH_MAX = 0.060
RIM_TOL = 0.004
BOTTOM_CENTRAL = 0.25
HANDLE_MIN = 10
HANDLE_MAX = 20
HANDLE_DEPTH_MAX = 0.40
BREAK_BUFFER = 0.0


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    high = (data["High"] if "High" in data.columns else data["Close"]).to_numpy(dtype=float)
    low = (data["Low"] if "Low" in data.columns else data["Close"]).to_numpy(dtype=float)
    close = data["Close"].to_numpy(dtype=float)
    n = len(close)

    # End-of-day flag: last bar of each calendar session (force flat, no overnight).
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()
    eod = np.empty(n, dtype=bool)
    if n:
        eod[-1] = True
        eod[:-1] = day[1:] != day[:-1]

    # Strict cups are RARE, so we gate cheaply BEFORE the expensive cup search.
    # Cheapest necessary condition for a breakout at t with SOME handle length H in
    # [HANDLE_MIN, HANDLE_MAX]: the bar must close above the highest handle high it
    # could break — i.e. above the MINIMUM over H of (max High in [t-H .. t-1]).
    # The min-over-H of a rolling-window max is just the max of the SHORTEST window
    # (HANDLE_MIN), so close[t] must exceed the HANDLE_MIN-bar prior high. Bars that
    # fail this can NEVER be a breakout for any allowed handle -> skip the cup search.
    prior_high_min = pd.Series(high).rolling(HANDLE_MIN).max().shift(1).to_numpy()
    breakout_gate = close > prior_high_min   # NaN compares False -> auto-skips warmup

    enter = np.zeros(n, dtype=bool)
    handle_low_at = np.full(n, np.nan)   # handle low for the chosen pattern at t

    # Smallest index a candidate breakout bar can occupy.
    start = HANDLE_MIN + CUP_MIN
    for t in range(start, n):
        if eod[t] or not breakout_gate[t]:
            continue  # never enter on the EOD bar; skip non-breakout bars
        # Search handle lengths (longest first) then cup lengths (longest first);
        # take the first geometrically valid pattern.
        found = False
        max_h = min(HANDLE_MAX, t - CUP_MIN)
        for H in range(max_h, HANDLE_MIN - 1, -1):
            h_lo_idx = t - H
            handle_high = high[h_lo_idx:t].max()       # handle bars [t-H .. t-1]
            # breakout must clear THIS handle's high (else this H can't be the pattern)
            if close[t] <= handle_high * (1.0 + BREAK_BUFFER):
                continue
            handle_low = low[h_lo_idx:t].min()

            # Expand the cup window leftward one bar at a time, maintaining a running
            # bottom (cumulative min of Low) and its position. The right rim is fixed
            # (= high[h_lo_idx - 1]); the left rim is the OLDEST cup bar's High and so
            # changes as the window grows. This O(CUP_MAX) inner pass replaces a
            # quadratic re-slice for every cup length.
            right_rim = high[h_lo_idx - 1]
            running_bottom = np.inf
            bottom_idx = h_lo_idx - 1
            max_c = min(CUP_MAX, h_lo_idx)
            for C in range(1, max_c + 1):
                c_lo_idx = h_lo_idx - C            # oldest cup bar
                if low[c_lo_idx] < running_bottom:
                    running_bottom = low[c_lo_idx]
                    bottom_idx = c_lo_idx
                if C < CUP_MIN:
                    continue
                left_rim = high[c_lo_idx]
                if left_rim <= 0:
                    continue
                bottom = running_bottom
                depth = (left_rim - bottom) / left_rim
                if depth < CUP_DEPTH_MIN or depth > CUP_DEPTH_MAX:
                    continue
                # right rim recovered back near the left rim
                if abs(right_rim - left_rim) / left_rim > RIM_TOL:
                    continue
                # rounded U: the bottom must sit centrally in the cup, not at an edge
                bpos = (bottom_idx - c_lo_idx) / max(1, (C - 1))
                if bpos < BOTTOM_CENTRAL or bpos > (1.0 - BOTTOM_CENTRAL):
                    continue
                cup_height = left_rim - bottom
                if cup_height <= 0:
                    continue
                # handle must be SHALLOW relative to the cup height
                handle_pull = (handle_high - handle_low) / cup_height
                if handle_pull > HANDLE_DEPTH_MAX:
                    continue
                # handle should ride ABOVE the cup bottom (it's a high, tight pause)
                if handle_low <= bottom:
                    continue
                enter[t] = True
                handle_low_at[t] = handle_low
                found = True
                break
            if found:
                break

    first_price = float(close[0]) if n else 1.0
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # Forward pass -> held position per bar (pre-shift). Stateful: enter, hold, exit.
    held = np.zeros(n, dtype=np.int64)
    in_pos = False
    cur_handle_low = np.nan
    for i in range(n):
        if in_pos:
            if eod[i] or close[i] < cur_handle_low:   # exit -> flat this bar
                in_pos = False
                cur_handle_low = np.nan
            else:
                held[i] = full_position
        if (not in_pos) and enter[i] and not eod[i]:
            in_pos = True
            cur_handle_low = handle_low_at[i]
            held[i] = full_position

    # .shift(1): act on the bar AFTER the signal bar (no look-ahead).
    target_arr = np.empty(n, dtype=np.int64)
    if n:
        target_arr[0] = 0
        target_arr[1:] = held[:-1]

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
