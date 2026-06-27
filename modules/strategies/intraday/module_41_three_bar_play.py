"""
module_41_three_bar_play.py — intraday THREE-BAR PLAY continuation (long/flat).

LONG / FLAT only (the BacktestEngine cannot short — bearish == flat).

Pattern (a classic momentum "three-bar play"):

  bar1  STRONG UP BAR (the "ignition" bar):
        a large, decisively bullish bar — it closes up and its true range is wide
        relative to recent volatility. We require:
          * bullish        : Close[1] > Open[1]
          * wide range     : (High[1]-Low[1]) >= STRONG_ATR_MULT * ATR
          * closes strong  : it closes in the upper part of its own range
                             (Close[1] >= Low[1] + STRONG_CLOSE_FRAC * range1)

  bar2  SMALL INSIDE / PULLBACK BAR (the "rest" bar):
        a narrow pause that HOLDS bar1's gains — a shallow, low-range consolidation
        right on top of the ignition bar, not a reversal. We require:
          * narrow range   : (High[2]-Low[2]) <= INSIDE_RANGE_FRAC * range1
                             (bar2 is much smaller than bar1)
          * holds the gain : Low[2] >= Low[1] + HOLD_FRAC * range1
                             (bar2 does NOT give back most of bar1's move — its low
                             stays in the upper portion of bar1's range)
          * not a new leg  : High[2] <= High[1] + tiny tolerance, i.e. it does not
                             already break out on its own (a true inside-ish pause).

  bar3  BREAKOUT / CONTINUATION (the trade trigger):
        go LONG when a later bar trades/closes ABOVE bar2's high. We use a CLOSE
        above bar2 high as the trigger (consistent, no intrabar look-ahead games):
          * breakout       : Close[3] > High[2]

  EXIT -> FLAT when EITHER:
          * breakdown      : Close < bar2 low   (the pullback floor failed)
          * timed out      : held >= HOLD_BARS bars (continuation didn't follow through)
          * end of day     : last RTH bar of the session (no overnight holds)

THRESHOLDS (exact, all tunable in one place):
    ATR_BARS          = 14     # ATR look-back for the volatility yardstick (bars)
    STRONG_ATR_MULT   = 1.5    # bar1 range must be >= 1.5x ATR (a genuinely big bar)
    STRONG_CLOSE_FRAC = 0.60   # bar1 must close in the top 40% of its own range
    INSIDE_RANGE_FRAC = 0.60   # bar2 range <= 60% of bar1 range (a real, smaller pause)
    HOLD_FRAC         = 0.40   # bar2 low must sit >= 40% up into bar1's range
    BREAK_TOL         = 0.0    # bar2 high may equal bar1 high (<=); strict otherwise
    HOLD_BARS         = 20     # max ~20 min in a trade before a forced flat exit

Threshold rationale (honest): the "textbook" three-bar play (e.g. bar1 > 2-3x ATR,
bar2 a strict inside bar fully engulfed by bar1) is extremely rare on 1-min large-cap
bars — it fires a handful of times across 4 years, a statistically meaningless
sample. The values above were loosened on SAMPLE ADEQUACY (a trade-frequency sweep,
NOT on returns) so that each ticker produces a usable count, while still demanding a
genuinely strong ignition bar (>=1.5x ATR, strong close) and a real, smaller,
gain-holding pause (<=60% range, low in the upper 60% of bar1). No threshold was
chosen by looking at PnL.

No look-ahead:
  Detection is STATEFUL (enter on the breakout bar, hold until an exit fires). We
  build a per-bar position-state array in ONE forward pass where bar i only ever
  reads data[:i+1], then .shift(1) the result so the engine acts on the bar AFTER
  the decision (you can only act on the breakout on the next bar). The engine reads
  the position via O(1) positional array lookup (idx-based) — .loc is far too slow
  at ~390k intraday bars (same pattern as modules 05/21/23).

Sessions are respected: the bar1/bar2/bar3 triplet never spans a day boundary, and
every position is closed flat at the last bar of each RTH day (EOD exit).
"""

import numpy as np
import pandas as pd

# --- pattern thresholds -----------------------------------------------------
ATR_BARS = 14            # ATR look-back (bars) for the volatility yardstick
STRONG_ATR_MULT = 1.5    # bar1 range must be >= this * ATR  (strong ignition bar)
STRONG_CLOSE_FRAC = 0.60 # bar1 close must be in the top (1-frac) of its own range
INSIDE_RANGE_FRAC = 0.60 # bar2 range must be <= this * bar1 range (narrow pause)
HOLD_FRAC = 0.40         # bar2 low must sit >= this far up into bar1's range
BREAK_TOL = 0.0          # bar2 high <= bar1 high * (1 + BREAK_TOL)  (inside-ish)
HOLD_BARS = 20           # max bars held before a forced flat exit
# ---------------------------------------------------------------------------


def _atr(high, low, close, n):
    """Wilder-style true range, simple-mean ATR over n bars (numpy, causal)."""
    prev_close = np.empty_like(close)
    prev_close[0] = close[0]
    prev_close[1:] = close[:-1]
    tr = np.maximum.reduce([
        high - low,
        np.abs(high - prev_close),
        np.abs(low - prev_close),
    ])
    atr = pd.Series(tr).rolling(n).mean().to_numpy()
    return atr


def _build_position_state(data: pd.DataFrame) -> np.ndarray:
    """One forward pass -> per-bar desired position state (1 = long, 0 = flat).

    Bar i only reads bars <= i, so this is causal (the later .shift(1) in
    make_strategy adds the standard one-bar execution delay -> no look-ahead).
    """
    high = data["High"].to_numpy(dtype=float)
    low = data["Low"].to_numpy(dtype=float)
    open_ = data["Open"].to_numpy(dtype=float)
    close = data["Close"].to_numpy(dtype=float)
    n = len(close)

    atr = _atr(high, low, close, ATR_BARS)

    # Day id per bar so the triplet / EOD never cross a session boundary.
    day = pd.Series(data.index, index=data.index).dt.normalize().to_numpy()

    state = np.zeros(n, dtype=np.int64)

    in_pos = False
    bar2_low = 0.0          # exit-on-breakdown floor of the active pattern
    bars_held = 0

    for i in range(n):
        # EOD: force flat on the last bar of the session (no overnight hold).
        is_last_of_day = (i == n - 1) or (day[i + 1] != day[i])

        if in_pos:
            bars_held += 1
            breakdown = close[i] < bar2_low
            timed_out = bars_held >= HOLD_BARS
            if breakdown or timed_out or is_last_of_day:
                in_pos = False
                state[i] = 0
            else:
                state[i] = 1
            continue

        # --- flat: look for a fresh three-bar play, never enter on the last bar ---
        # Bar i is the candidate BREAKOUT bar (bar3). bar2 = i-1, bar1 = i-2.
        if is_last_of_day or i < 2:
            state[i] = 0
            continue

        b1, b2 = i - 2, i - 1
        # Triplet must live inside one session and have a valid ATR.
        if day[b1] != day[i] or not np.isfinite(atr[b2]) or atr[b2] <= 0:
            state[i] = 0
            continue

        range1 = high[b1] - low[b1]
        range2 = high[b2] - low[b2]
        if range1 <= 0:
            state[i] = 0
            continue

        # bar1 — strong up bar.
        bar1_bullish = close[b1] > open_[b1]
        bar1_wide = range1 >= STRONG_ATR_MULT * atr[b2]
        bar1_strong_close = close[b1] >= low[b1] + STRONG_CLOSE_FRAC * range1

        # bar2 — small inside/pullback bar that holds bar1's gains.
        bar2_narrow = range2 <= INSIDE_RANGE_FRAC * range1
        bar2_holds = low[b2] >= low[b1] + HOLD_FRAC * range1
        bar2_inside = high[b2] <= high[b1] * (1.0 + BREAK_TOL)

        # bar3 — continuation breakout above bar2 high.
        breakout = close[i] > high[b2]

        if (bar1_bullish and bar1_wide and bar1_strong_close
                and bar2_narrow and bar2_holds and bar2_inside
                and breakout):
            in_pos = True
            bars_held = 0
            bar2_low = low[b2]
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
