"""
portfolio_engine.py — combine multiple standalone strategies into one portfolio.

Design (chosen as the standard portfolio-of-strategies approach; documented in
Finding 18): each "sleeve" is a standalone strategy run through the SAME locked
BacktestEngine to produce a daily return stream. The portfolio combines those
streams with allocator weights computed from TRAILING data only (shift(1), no
look-ahead), rebalanced daily.

    sleeve_returns(name, make_fn, ticker)  -> (returns Series, equity Series)
    allocator_equal / _risk_parity / _kelly(returns_df) -> weights DataFrame
    run_portfolio(sleeves, allocator)      -> {weights, sleeve_equity, equity, metrics}

This composes the existing single-strategy modules without touching them. Engine
params are unchanged (capital 100k, commission 0.1%, slippage 0.05%).
"""

import numpy as np
import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load

CAPITAL = 100_000
VOL_WINDOW = 60          # trailing window for risk-parity / Kelly stats
RISK_FREE = 0.04


# ---------------------------------------------------------------------------
# Sleeve = one standalone strategy's daily return stream (via BacktestEngine)
# ---------------------------------------------------------------------------

def sleeve_returns(make_fn, ticker, warmup=30, allow_holdout=False, data=None):
    """Run one strategy through BacktestEngine; return (daily_returns, equity) indexed by date."""
    if data is None:
        data = load(ticker, include_holdout=allow_holdout) if allow_holdout else load(ticker)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, make_fn(data), warmup_periods=warmup, allow_holdout=allow_holdout)
    eq = pd.Series(eng.equity_curve, index=data.index, name="equity")
    ret = eq.pct_change().fillna(0.0)
    return ret, eq


# ---------------------------------------------------------------------------
# Allocators: returns_df (dates x sleeves) -> weights (dates x sleeves), rows sum to 1.
# All use only trailing info (rolling + shift(1)) -> no look-ahead.
# ---------------------------------------------------------------------------

def allocator_equal(returns_df):
    n = returns_df.shape[1]
    return pd.DataFrame(1.0 / n, index=returns_df.index, columns=returns_df.columns)


def allocator_risk_parity(returns_df, window=VOL_WINDOW):
    vol = returns_df.rolling(window).std().shift(1)
    inv = 1.0 / vol.replace(0, np.nan)
    inv = inv.fillna(0.0)
    w = inv.div(inv.sum(axis=1).replace(0, np.nan), axis=0)
    return _fallback_equal(w, returns_df)


def allocator_kelly(returns_df, window=VOL_WINDOW):
    mu = returns_df.rolling(window).mean().shift(1)
    var = returns_df.rolling(window).var().shift(1)
    kelly = (mu / var.replace(0, np.nan)).clip(lower=0.0)     # long-only: no negative bets
    kelly = kelly.fillna(0.0)
    w = kelly.div(kelly.sum(axis=1).replace(0, np.nan), axis=0)
    return _fallback_equal(w, returns_df)


def _fallback_equal(weights, returns_df):
    """Before the trailing window fills (all-NaN rows), fall back to equal weight."""
    eq = allocator_equal(returns_df)
    return weights.where(weights.sum(axis=1) > 0, eq)


# ---------------------------------------------------------------------------
# Portfolio assembly + metrics
# ---------------------------------------------------------------------------

def metrics_from_returns(ret: pd.Series, rf=RISK_FREE):
    """Same metric definitions as BacktestEngine.calculate_metrics, for a return series."""
    eq = (1 + ret).cumprod()
    total_return = float(eq.iloc[-1] - 1)
    n = len(eq)
    ann = (1 + total_return) ** (252 / n) - 1
    excess = ret - rf / 252
    sharpe = float(excess.mean() / excess.std() * np.sqrt(252)) if excess.std() > 0 else 0.0
    dd = (eq - eq.cummax()) / eq.cummax()
    max_dd = float(dd.min())
    calmar = ann / abs(max_dd) if max_dd != 0 else float("nan")
    return {
        "total_return": round(total_return, 4),
        "annualised_return": round(float(ann), 4),
        "sharpe_ratio": round(sharpe, 4),
        "max_drawdown": round(max_dd, 4),
        "calmar_ratio": round(float(calmar), 4) if not np.isnan(calmar) else float("nan"),
    }


def run_portfolio(sleeves: dict, allocator=allocator_equal):
    """sleeves: {name: returns_series}. Align on common dates, weight, combine.

    Returns dict with weights, per-sleeve equity, total equity, and metrics.
    """
    returns_df = pd.DataFrame(sleeves).dropna(how="any")
    weights = allocator(returns_df)
    # weights already reflect info up to t-1 (allocators shift internally); apply same-day.
    port_ret = (weights * returns_df).sum(axis=1)
    equity = (1 + port_ret).cumprod() * CAPITAL
    sleeve_equity = {c: (1 + returns_df[c]).cumprod() * CAPITAL for c in returns_df.columns}
    return {
        "weights": weights,
        "returns": port_ret,
        "equity": equity,
        "sleeve_equity": sleeve_equity,
        "metrics": metrics_from_returns(port_ret),
        "n_days": len(returns_df),
        "start": str(returns_df.index[0].date()),
        "end": str(returns_df.index[-1].date()),
    }


ALLOCATORS = {
    "equal": allocator_equal,
    "risk_parity": allocator_risk_parity,
    "kelly": allocator_kelly,
}
