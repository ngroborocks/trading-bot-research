"""
module_20_vwap_reclaim.py — VWAP reclaim/reject intraday signal (long/flat only).

Session-anchored VWAP resets each calendar day:
    typical = (High + Low + Close) / 3
    vwap    = cumsum(typical * Volume) / cumsum(Volume)   (per trading day)

Signal (long/flat, no shorting):
    RECLAIM  -> go LONG  when Close crosses from BELOW to ABOVE VWAP
    REJECT   -> go FLAT  when Close crosses back from ABOVE to BELOW VWAP
The position is held between a reclaim and the next reject. Crossings are detected
on the raw Close-vs-VWAP relationship; the resulting per-bar target is .shift(1)'d
so the engine acts on yesterday-known information only (no look-ahead).

VWAP is session-anchored — the correct intraday definition — so this is a
day-trading signal, not a daily-bar result. Position convention matches the other
intraday modules: full = 95% of capital sized at the first bar.
"""

import numpy as np
import pandas as pd


def vwap(data):
    """Session-anchored VWAP (resets each calendar day). Falls back to typical price
    if Volume is unavailable."""
    typical = (data["High"] + data["Low"] + data["Close"]) / 3 \
        if {"High", "Low"}.issubset(data.columns) else data["Close"]
    if "Volume" not in data.columns or data["Volume"].sum() == 0:
        return typical
    day = pd.Series(data.index, index=data.index).dt.normalize()
    pv = (typical * data["Volume"]).groupby(day).cumsum()
    vol = data["Volume"].groupby(day).cumsum().replace(0, np.nan)
    return (pv / vol).fillna(typical)


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]
    vw = vwap(data)

    above = close > vw
    below = close < vw
    prev_below = below.shift(1).fillna(False)
    prev_above = above.shift(1).fillna(False)

    reclaim = above & prev_below   # crossed from below -> above: enter LONG
    reject = below & prev_above    # crossed from above -> below: exit FLAT

    # Forward-fill position state between events: 1 from a reclaim until the next
    # reject (which sets 0). Bars with neither event inherit the prior state.
    state = pd.Series(np.nan, index=data.index)
    state[reclaim] = 1.0
    state[reject] = 0.0
    state = state.ffill().fillna(0.0)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    target = (state * full_position).shift(1).fillna(0).astype(int)
    # Positional array lookup (O(1)/bar) — .loc is too slow at ~390k intraday bars.
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
