"""
module_02a_momentum.py — classic time-series (12-1) momentum.

Signal (Moskowitz/Ooi/Pedersen 2012 time-series momentum, Jegadeesh-Titman 12-1):
    momentum = Close[t-21] / Close[t-252] - 1      (12-month return, skip last month)
    long (full position) if momentum > 0, else flat (cash).

The 21-day skip avoids the well-documented short-term reversal in the most recent
month. Position is shift(1)'d so the trade at bar t uses only data through t-1.

Same position convention as module_01a (full = 95% of capital at the first bar,
flat = 0) so all modules are comparable on one BacktestEngine config.
"""

import pandas as pd

LOOKBACK = 252      # ~12 trading months
SKIP = 21           # ~1 trading month


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    close = data["Close"]
    momentum = close.shift(SKIP) / close.shift(LOOKBACK) - 1.0

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))

    target = (momentum > 0).astype(int) * full_position
    target = target.shift(1).fillna(0).astype(int)   # no look-ahead

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy
