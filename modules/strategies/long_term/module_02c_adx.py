"""
module_02c_adx.py — ADX(14) trend-strength filter (Wilder).

ADX measures trend *strength* (not direction); +DI/-DI give direction.
Signal:
    long (full) when ADX > 25  AND  +DI > -DI   (strong confirmed uptrend)
    flat otherwise.

Wilder smoothing is approximated with an EMA of alpha = 1/period (the standard
pandas equivalent). Position is shift(1)'d so the trade at bar t uses only data
through t-1. Needs High/Low/Close columns.

Same position convention as module_01a (full = 95% of capital at first bar).
"""

import numpy as np
import pandas as pd

PERIOD = 14
ADX_THRESHOLD = 25.0


def _adx(high, low, close, period=PERIOD):
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()],
                   axis=1).max(axis=1)

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    plus_dm = pd.Series(plus_dm, index=high.index)
    minus_dm = pd.Series(minus_dm, index=high.index)

    alpha = 1.0 / period
    atr = tr.ewm(alpha=alpha, adjust=False).mean()
    plus_di = 100 * plus_dm.ewm(alpha=alpha, adjust=False).mean() / atr.replace(0, np.nan)
    minus_di = 100 * minus_dm.ewm(alpha=alpha, adjust=False).mean() / atr.replace(0, np.nan)

    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=alpha, adjust=False).mean()
    return adx, plus_di, minus_di


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    adx, plus_di, minus_di = _adx(data["High"], data["Low"], data["Close"])

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    long_signal = (adx > ADX_THRESHOLD) & (plus_di > minus_di)
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy
