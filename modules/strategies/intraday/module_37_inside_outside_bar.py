"""
module_37_inside_outside_bar.py — Inside-bar breakout (intraday, long/flat only).

LONG / FLAT only (the BacktestEngine cannot short).

PATTERN — the INSIDE BAR (compression / coiling):
    Bar i is an "inside bar" when it is fully engulfed by the prior bar's range:
        High[i] <= High[i-1]   AND   Low[i] >= Low[i-1]
    i.e. a lower high AND a higher low -> a narrowing of range, read by traders
    as a coil/consolidation that often precedes a directional expansion.

SIGNAL — upside breakout of an inside bar:
    Once an inside bar forms, its High becomes the breakout trigger and its Low
    the invalidation level. We arm a pending breakout level (= the inside bar's
    High) and an invalidation level (= the inside bar's Low). Then:
        entry -> LONG : a later bar's Close exceeds the inside-bar High
                        (an upside breakout of the compression range).
        exit  -> FLAT : a later bar's Close breaks below the inside-bar Low
                        (the coil resolved DOWN instead -> bearish, expressed
                        as flat since the engine is long/flat only),
                        OR end of day (no overnight holds).
    A fresh inside bar that forms while we are flat re-arms the trigger to the
    newest inside bar's High/Low. If a NEW inside bar forms while we are already
    long, we keep the original invalidation low (we do not tighten on every new
    coil — that would be an extra tuned rule); we simply ride until the stop-low
    breaks or EOD.

THRESHOLDS (exact): NONE beyond the strict OHLC inequalities above. No percentage
buffer on the breakout/breakdown (a buffer is a free parameter to tune; left
strict so the result is honest rather than fitted). Inside/outside definitions
use <= / >= and > / < respectively as written below.

STATE: stateful (arm-on-inside-bar, enter-on-breakout, exit-on-breakdown/EOD).
Built with a forward pass over precomputed boolean/level arrays, then .shift(1)'d
so entries/exits act on the bar AFTER the signal bar (no look-ahead). Day-boundary
aware: state resets each calendar day and the position is forced flat at EOD.
Lookups are O(1) positional array reads (.loc is far too slow at ~390k bars).

LIMITATION (stated up front): the symmetric play — a DOWNSIDE breakout of an
inside bar (close below the inside-bar low) — is a SHORT. The engine is long/flat
only, so that half of the pattern is uncapturable here and is simply not traded.

NOTE (outside bars): the "outside bar" (expansion: High>prior High AND Low<prior
Low) is computed for the reporting/runner layer only — it is a diagnostic for how
often expansion bars precede continuation, NOT a traded signal in this module.
"""

import numpy as np
import pandas as pd


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    high = data["High"] if "High" in data.columns else data["Close"]
    low = data["Low"] if "Low" in data.columns else data["Close"]
    close = data["Close"]

    h = high.to_numpy(dtype=float)
    l = low.to_numpy(dtype=float)
    c = close.to_numpy(dtype=float)
    n = len(c)

    prev_h = high.shift(1).to_numpy(dtype=float)
    prev_l = low.shift(1).to_numpy(dtype=float)

    # Inside bar: lower-or-equal high AND higher-or-equal low vs the prior bar.
    inside = (h <= prev_h) & (l >= prev_l)
    inside[0] = False  # no prior bar for bar 0

    # End-of-day flag: last bar of each calendar session (force flat overnight).
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()
    eod = np.empty(n, dtype=bool)
    eod[-1] = True
    eod[:-1] = day[1:] != day[:-1]
    new_day = np.empty(n, dtype=bool)
    new_day[0] = True
    new_day[1:] = day[1:] != day[:-1]

    first_price = float(c[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # Forward pass -> held position per bar (pre-shift).
    #   - armed trigger (inside-bar High) and stop (inside-bar Low) when flat.
    #   - enter long on a Close above the armed trigger.
    #   - exit flat on a Close below the held stop-low or at EOD.
    held = np.zeros(n, dtype=np.int64)
    in_pos = False
    armed = False
    trig_high = np.nan
    stop_low = np.nan

    for i in range(n):
        if new_day[i]:           # new session -> start flat, disarm
            in_pos = False
            armed = False
            trig_high = np.nan
            stop_low = np.nan

        if in_pos:
            if c[i] < stop_low or eod[i]:   # invalidation or session end -> flat
                in_pos = False
                armed = False
            else:
                held[i] = full_position
        else:
            # While flat, an armed inside bar can trigger an entry this bar.
            if armed and (not eod[i]) and c[i] > trig_high:
                in_pos = True
                armed = False
                held[i] = full_position

        # A fresh inside bar (while still flat after the above) (re)arms the
        # trigger to the newest coil. Don't arm on the EOD bar (can't enter next).
        if (not in_pos) and inside[i] and (not eod[i]):
            armed = True
            trig_high = h[i]
            stop_low = l[i]

    # .shift(1): act on the bar AFTER the signal bar (no look-ahead).
    target_arr = np.empty(n, dtype=np.int64)
    target_arr[0] = 0
    target_arr[1:] = held[:-1]

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
