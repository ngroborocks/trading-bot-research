"""
module_39_liquidity_sweep.py — liquidity-sweep (stop-run) reversal, intraday.

LONG / FLAT only (the BacktestEngine cannot short).

CONCEPT — sweep BELOW a recent swing low (a "stop run" / bear trap):
    Resting stop-loss orders cluster just under an obvious recent swing low. A
    sharp move that pierces BELOW that low triggers (sweeps) those stops, then
    "quickly reverses" back ABOVE the swept level — the breakdown had no real
    follow-through, it only existed to take liquidity. Sellers/late shorts are
    trapped, and a long-side reversal follows. We go LONG on the reversal.

SIGNAL (exact):
    swing_low[i] = trailing SWING_WINDOW-bar MIN of Low, computed up to and
        INCLUDING the prior bar (Low.rolling(W).min().shift(1)). The current
        bar's own low can never define the level it must sweep & reclaim.

    A "sweep" is detected on bar i when BOTH:
        (1) within the last CONFIRM_WINDOW bars (i-CONFIRM_WINDOW+1 .. i) at
            least one bar's Low pierced BELOW swing_low[i] — the stop run; and
        (2) Close[i] reverses back ABOVE that same swing_low[i] — the reclaim.
    Requiring the pierce to have happened within a short trailing window (not
    only on the reclaim bar itself) is what separates a true *sweep + quick
    reversal* from module_23's strict same-bar wick reclaim: the spike down and
    the snap-back may land on adjacent bars at 1-min resolution.

    To keep this a genuine "quick" reversal (and not a slow grind back up over
    half an hour), the swept level must still be the *current* trailing low —
    i.e. the reclaim fires while swing_low is the same level that was just run.

    entry -> go LONG (full position) on the reclaim bar.

    exit -> FLAT when EITHER:
        new lower low : Close[i] < swing_low[i]  (sweep failed; real breakdown)
        end of day    : last RTH bar of the session (no overnight holds)

THRESHOLDS (exact):
    SWING_WINDOW   = 30 bars  (~30 min on 1-min bars; the recent intraday floor)
    CONFIRM_WINDOW = 5  bars  (the pierce must be within the last 5 bars of the
                               reclaim — "quickly reverses"). Kept small and
                               fixed rather than tuned per ticker.
    No percentage buffer on the pierce/reclaim — strict Low<level<Close tests,
    so the result is honest rather than fitted.

POSITION STATE: the long is HELD from the reclaim bar until an exit fires. This
is stateful, so the target array is built with a forward pass over precomputed
boolean columns, then .shift(1)'d (enter/exit act on the NEXT bar -> no
look-ahead). Lookups are O(1) positional array reads (.loc is far too slow at
~390k bars).

LIMITATION (stated up front): the MIRROR pattern — a sweep ABOVE a recent swing
HIGH that quickly reverses back below (a bull trap / stop run on longs) — is a
SHORT. The engine is long/flat only, so that half of the edge is uncapturable
here and is simply not traded.
"""

import numpy as np
import pandas as pd

SWING_WINDOW = 30
CONFIRM_WINDOW = 5


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    low = data["Low"] if "Low" in data.columns else data["Close"]
    close = data["Close"]

    # Recent swing low = trailing min low, up to and INCLUDING the prior bar.
    swing_low = low.rolling(SWING_WINDOW).min().shift(1)

    # Did THIS bar's low pierce below the (prior) swing low?
    pierced = (low < swing_low).fillna(False).to_numpy()
    # Has a pierce occurred within the last CONFIRM_WINDOW bars (incl. this one)?
    pierced_recent = (
        pd.Series(pierced).rolling(CONFIRM_WINDOW, min_periods=1).max().astype(bool).to_numpy()
    )

    close_arr = close.to_numpy()
    swing_arr = swing_low.to_numpy()
    # Reclaim: close back above the swept swing low (NaN-safe via the comparison).
    reclaimed = close_arr > swing_arr
    # Entry: a recent stop-run sweep that has just snapped back above the level.
    enter = pierced_recent & reclaimed & ~np.isnan(swing_arr)
    # Exit trigger: a fresh lower low (close below the swing low -> real breakdown).
    new_lower_low = (close_arr < swing_arr) & ~np.isnan(swing_arr)

    # End-of-day flag: last bar of each calendar session (force flat, no overnight).
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()
    eod = np.empty(len(day), dtype=bool)
    eod[-1] = True
    eod[:-1] = day[1:] != day[:-1]
    # New-day flag: reset intraday state at the first bar of each session so a
    # sweep window never spans the overnight gap.
    new_day = np.empty(len(day), dtype=bool)
    new_day[0] = True
    new_day[1:] = day[1:] != day[:-1]

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # Forward pass -> held position per bar (pre-shift). Stateful: enter, hold, exit.
    held = np.zeros(len(close_arr), dtype=np.int64)
    in_pos = False
    for i in range(len(close_arr)):
        if new_day[i]:
            in_pos = False           # start every session flat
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
