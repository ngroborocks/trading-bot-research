"""
module_02b_meanrev.py — Bollinger-style z-score mean reversion (long-only).

Signal:
    z = (Close - SMA20) / STD20
    enter long (full) when z < -1   (oversold, 1 sigma below the 20-day mean)
    exit to flat       when z > +1   (overbought / reverted past the mean)
    otherwise hold the prior position.

The hold-until-revert behaviour is encoded by forward-filling the entry/exit
states. Position is shift(1)'d so the trade at bar t uses only data through t-1.

Same position convention as module_01a (full = 95% of capital at first bar).
"""

import numpy as np
import pandas as pd

WINDOW = 20
ENTRY_Z = -1.0
EXIT_Z = 1.0


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]
    mean = close.rolling(WINDOW).mean()
    std = close.rolling(WINDOW).std()
    z = (close - mean) / std.replace(0, np.nan)

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    # state: 1 on oversold entry, 0 on overbought exit, NaN otherwise -> ffill
    state = pd.Series(np.nan, index=close.index)
    state[z < ENTRY_Z] = 1.0
    state[z > EXIT_Z] = 0.0
    state = state.ffill().fillna(0.0)

    target = (state * full_position).shift(1).fillna(0).astype(int)  # no look-ahead

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy
