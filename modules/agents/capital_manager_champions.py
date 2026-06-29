"""
capital_manager_champions.py — Session 14 champion stack (v9, WS4).

Design LOCKED in paper/preregistration_s14.md (committed before any OOS, ff747fa).
The champion stack assembles ONLY the W1.3 champions (results/champions.json): the
two validated DEFENSIVE sleeves (01a EDGAR, 02a momentum) plus a buy-and-hold market
core (the "no champion -> use B&H" rule), equal-weight, then a 15% per-sleeve drawdown
overlay and a 15% portfolio vol target. Reuses the S13 v5/v6 mechanics verbatim
(no look-ahead — every overlay decision uses .shift(1)).
"""
import numpy as np
import pandas as pd

from modules import data_loader

CAP = 100_000
COST = 0.0015
DD_X = 0.15
VOL_TARGET = 0.15
VOL_WINDOW = 63
CHAMPION_SLEEVES = ["02a_SPY", "01a_GE", "01a_AAPL", "buyhold_SPY"]


def build_champion_sleeves(allow_holdout=False):
    """The 4 champion-stack sleeve return streams (3 strategy sleeves + B&H SPY core)."""
    from run_capital_manager import build_sleeves
    s = build_sleeves(allow_holdout=allow_holdout)
    spy = data_loader.load("SPY", include_holdout=allow_holdout) if allow_holdout else data_loader.load("SPY")
    bh_spy = spy["Close"].pct_change().fillna(0.0).rename("buyhold_SPY")
    return {
        "02a_SPY": s["02a_SPY"],
        "01a_GE": s["01a_GE"],
        "01a_AAPL": s["01a_AAPL"],
        "buyhold_SPY": bh_spy,
    }


def _stack_weights_series(R, dd_x, vol_target, vol_window):
    """Shared mechanic: per-sleeve DD-overlay weights W (rows sum to 1) and the
    portfolio vol-target exposure scalar series. No look-ahead (everything .shift(1))."""
    eq = (1 + R).cumprod()
    dd = eq / eq.cummax() - 1.0
    active = (dd.shift(1) > -dd_x).astype(float)                    # in DD>X -> drop (use t-1)
    W = active.div(active.sum(axis=1).replace(0, np.nan), axis=0).fillna(1.0 / R.shape[1])
    turn = W.diff().abs().sum(axis=1).fillna(0.0)
    base = (W * R).sum(axis=1) - COST * turn
    rvol = base.rolling(vol_window).std().shift(1) * np.sqrt(252)
    expo = (vol_target / rvol).clip(upper=1.0).fillna(1.0)          # de-risk only, cap 1.0
    return W, expo, base, turn


def champion_stack(allow_holdout=False, dd_x=DD_X, vol_target=VOL_TARGET, vol_window=VOL_WINDOW):
    """Daily return stream of the champion stack (v9). No look-ahead (overlays .shift(1))."""
    R = pd.DataFrame(build_champion_sleeves(allow_holdout)).dropna(how="any")
    W, expo, base, _ = _stack_weights_series(R, dd_x, vol_target, vol_window)
    return (base * expo).rename("ret")


def champion_stack_weights(allow_holdout=True, dd_x=DD_X, vol_target=VOL_TARGET, vol_window=VOL_WINDOW):
    """Today's allocation for LIVE trading: (per-sleeve DD-overlay weight Series over the 4
    sleeves, vol-target exposure scalar, as-of date). The live runner multiplies these by
    each sleeve's current LONG/FLAT signal to get instrument target weights — same mechanic
    the backtest uses, read at the last cached bar."""
    R = pd.DataFrame(build_champion_sleeves(allow_holdout)).dropna(how="any")
    W, expo, _, _ = _stack_weights_series(R, dd_x, vol_target, vol_window)
    return W.iloc[-1], float(expo.iloc[-1]), R.index[-1]
