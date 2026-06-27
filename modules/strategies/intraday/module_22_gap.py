"""
module_22_gap.py — intraday gap-and-go / gap-fill (LONG/FLAT only).

DATA CAVEAT (read first):
    Our cached intraday bars are REGULAR-TRADING-HOURS only (09:30-16:00 ET); the
    premarket session is NOT available. A "true" gap is the premarket/open print
    versus the prior day's regular close. We cannot measure that. Instead we define
    the gap as:

        gap_pct = today's FIRST RTH bar open / yesterday's LAST RTH close - 1

    This understates real gaps (overnight moves that fade before 09:30 are invisible)
    and the 09:30 open already reflects opening-auction price discovery. Treat every
    result here as a proxy, not a real premarket-gap edge.

ENGINE CAVEAT:
    The BacktestEngine is LONG/FLAT only (it cannot short). The classic "gap-fill
    FADE" (short a gap-up, cover at prior close) is therefore impossible. We
    implement two LONG-only variants instead:

      mode="go"   GAP-AND-GO (gap UP): on a gap up >= +GAP_PCT, go LONG once the
                  first CONFIRM_BARS RTH bars hold ABOVE the session open
                  (continuation). Exit FLAT on a reversal below the session open,
                  or at the last RTH bar of the day (EOD flat).

      mode="fill" GAP-FILL LONG (gap DOWN): on a gap down <= -GAP_PCT, go LONG when
                  price reclaims the prior-day close (the gap "fills" upward). Exit
                  FLAT if price then breaks back below the session open, or at EOD.

Both are intraday-only: every position is forced flat on the day's last RTH bar.

NO LOOK-AHEAD:
    Signals are computed on bar i's information then .shift(1)'d, so the engine acts
    on bar i with information available at bar i-1 (same convention as modules 05/10).
    The session open and prior close used at bar i are known by the open of that bar,
    so referencing them within the same session is not look-ahead; the .shift(1) on
    the final target is what guarantees the trade executes one bar late.

Target array is precomputed and indexed by integer bar position (O(1)/bar) — .loc is
far too slow at ~390k intraday bars.
"""

import numpy as np
import pandas as pd

GAP_PCT = 0.01        # gap threshold (1%)
CONFIRM_BARS = 15     # RTH bars of continuation to confirm a gap-and-go entry


def _session_target(close, opens, mode):
    """Build the raw (un-shifted) target-fraction series in {0,1} per bar.

    Parameters
    ----------
    close, opens : pd.Series   RTH Close / Open, tz-naive ET index, sorted.
    mode : "go" | "fill"

    Returns a boolean pd.Series (True = want to be LONG on this bar).
    """
    day = pd.Series(close.index, index=close.index).dt.normalize()

    # First-open / last-close per session (used only intraday + against PRIOR day).
    sess_open = opens.groupby(day).transform("first")           # today's first RTH open
    # Map each day -> its PRIOR day's last RTH close.
    last_close_by_day = close.groupby(day).last()
    prior_close_by_day = last_close_by_day.shift(1)
    prior_close = day.map(prior_close_by_day)                    # yesterday's last RTH close

    # Bar position within the session (0 = first RTH bar of the day).
    bar_in_day = close.groupby(day).cumcount()
    bars_in_day = close.groupby(day).transform("size")
    is_last_bar = bar_in_day == (bars_in_day - 1)

    gap_pct = sess_open / prior_close - 1.0

    long = pd.Series(False, index=close.index)

    if mode == "go":
        gap_up = gap_pct >= GAP_PCT
        # Did the first CONFIRM_BARS bars all hold above the session open?
        held_above_open = (close >= sess_open)
        early = bar_in_day < CONFIRM_BARS
        # cumulative count of "held above open" over the early window, per day
        held_cumsum = (held_above_open & early).groupby(day).cumsum()
        confirmed = held_cumsum >= CONFIRM_BARS          # window fully held
        # Enter only after the confirmation window AND while still above open.
        long = gap_up & (bar_in_day >= CONFIRM_BARS) & confirmed & (close >= sess_open)

    elif mode == "fill":
        gap_down = gap_pct <= -GAP_PCT
        reclaimed = close >= prior_close                 # gap has filled upward
        # Stay long while above the session open (stop if it breaks back down).
        long = gap_down & reclaimed & (close >= sess_open)

    else:
        raise ValueError(f"unknown mode {mode!r}")

    # Force flat on the last RTH bar of every session (intraday-only).
    long = long & ~is_last_bar
    # Drop bars where the gap is undefined (first session has no prior close).
    long = long & prior_close.notna() & sess_open.notna()
    return long.fillna(False)


def make_strategy(ticker, data, initial_capital=100_000.0, mode="go",
                  capital_fraction=0.95):
    """Return an idx-based strategy(history, idx) -> target shares.

    mode="go"   -> gap-and-go on gap-UP days (default)
    mode="fill" -> gap-fill long on gap-DOWN days
    """
    close = data["Close"]
    opens = data["Open"] if "Open" in data.columns else close

    long_signal = _session_target(close, opens, mode)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
