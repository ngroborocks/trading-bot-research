"""
module_05_intraday_tech.py — day-trading technical signal (VWAP / RSI / MACD / EMA crossover).

STATUS: ready-to-run, NOT yet validated on real data. Intraday (1-minute) bars are
not cached and Alpaca keys are unavailable (see HANDOFF "Open Blockers" B2). This
module is written against the standard OHLCV interface so it backtests through the
SAME BacktestEngine the moment minute bars exist:

    from modules.intraday_loader import load_intraday
    from modules.backtest_engine import BacktestEngine
    data = load_intraday("AAPL", "1Min")          # needs ALPACA_KEY / ALPACA_SECRET
    eng = BacktestEngine(); eng.run(data, make_strategy("AAPL", data), warmup_periods=30)

Combined long/flat signal (long only, intraday trend-confirmation):
    long when ALL of:
        EMA(9) > EMA(21)              fast-over-slow uptrend
        MACD line > MACD signal       momentum confirmation
        Close > VWAP                  trading above session value
        RSI(14) < 70                  not overbought (avoid chasing)
    else flat.

VWAP is session-anchored (resets each calendar day) — the correct intraday
definition; on daily bars it degenerates to the typical price (so the daily run
below is a CODE smoke test only, never a day-trading result).

Signals are .shift(1)'d (no look-ahead). Same position convention as the long-term
modules (full = 95% of capital at the first bar).
"""

import numpy as np
import pandas as pd


def ema(s, span):
    return s.ewm(span=span, adjust=False).mean()


def rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


def macd(close, fast=12, slow=26, signal=9):
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line, signal)
    return macd_line, signal_line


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
    trend = ema(close, 9) > ema(close, 21)
    macd_line, signal_line = macd(close)
    above_vwap = close > vwap(data)
    not_overbought = rsi(close) < 70

    long_signal = trend & (macd_line > signal_line) & above_vwap & not_overbought

    first_price = float(close.iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    target = (long_signal.astype(int) * full_position).shift(1).fillna(0).astype(int)
    # Positional array lookup (O(1)/bar) — .loc is too slow at ~390k intraday bars.
    target_arr = target.to_numpy()

    def strategy(history: pd.DataFrame, idx: int) -> int:
        return int(target_arr[idx]) if idx < len(target_arr) else 0

    return strategy
