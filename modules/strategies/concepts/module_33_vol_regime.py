"""
module_33_vol_regime.py — VIX volatility-regime ON/OFF overlay (LONG/FLAT).

Question: does gating equity exposure by the VIX level improve RISK-ADJUSTED
return, or does it just cut return?

Two overlays, both LONG/FLAT (so they fit the locked BacktestEngine):
  (a) SPY buy&hold, but FLAT (cash) whenever VIX[t-1] > threshold.
  (b) the module_02a 12-1 momentum signal on SPY, ANDed with the VIX filter
      (long only when momentum says long AND VIX[t-1] <= threshold).

Thresholds tried: 20, 25, 30. Trying several and reporting the best would be
data-snooping, so ALL thresholds are reported.

Benchmarks (same engine, same SPY window, warmup 252):
  - plain SPY buy&hold
  - plain module_02a momentum on SPY

No look-ahead: the VIX gate uses VIX.shift(1) (yesterday's close decides today's
exposure); the momentum target is already shift(1)'d inside module_02a.

Data: ^VIX daily via yfinance (cached data/VIX.parquet, 2024+ hold-out stripped);
cached SPY via data_loader.load('SPY').
"""

import json
import os

import pandas as pd
import yfinance as yf

from modules.data_loader import load
from modules.backtest_engine import BacktestEngine
from modules.strategies.long_term.module_02a_momentum import make_strategy as momentum_strategy

_HOLDOUT_START = "2024-01-01"
_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
_VIX_CACHE = os.path.join(_DATA_DIR, "VIX.parquet")
_RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "..", "results", "module_33.json")

INITIAL_CAPITAL = 100_000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 252
THRESHOLDS = [20, 25, 30]
CAPITAL_FRACTION = 0.95


def load_vix():
    """^VIX daily close, cached at data/VIX.parquet, 2024+ hold-out stripped.

    yfinance returns the VIX *level* in Close. We cache the full download once
    then strip 2024+ on every read (same hold-out discipline as data_loader).
    """
    os.makedirs(_DATA_DIR, exist_ok=True)
    if os.path.exists(_VIX_CACHE):
        df = pd.read_parquet(_VIX_CACHE)
        print(f"[module_33] VIX: {len(df):,} rows from cache")
    else:
        print("[module_33] Downloading ^VIX (max history)...")
        df = yf.download("^VIX", period="max", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df.empty:
            raise ValueError("No data returned for ^VIX")
        df.to_parquet(_VIX_CACHE)
        print(f"[module_33] Saved {len(df):,} rows to {_VIX_CACHE}")

    df = df[df.index < _HOLDOUT_START]
    return df["Close"]


def _vix_gate(spy_index, vix, threshold):
    """Boolean Series on spy_index: True = exposure ALLOWED (VIX[t-1] <= thr).

    VIX is aligned onto SPY's trading days and shifted one bar (no look-ahead).
    Days with no prior VIX value are treated as NOT allowed (flat) — conservative
    and only affects the first bar.
    """
    v = vix.reindex(spy_index).ffill()
    allowed = (v.shift(1) <= threshold)
    return allowed.fillna(False)


def _buyhold_strategy(spy, allowed=None):
    """Long/flat buy&hold target. If `allowed` is given, FLAT on disallowed bars."""
    close = spy["Close"]
    first_price = float(close.iloc[0])
    full_position = max(1, int(INITIAL_CAPITAL * CAPITAL_FRACTION / first_price))

    if allowed is None:
        target = pd.Series(full_position, index=close.index)
    else:
        target = allowed.astype(int) * full_position
    target = target.astype(int)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy


def _momentum_vix_strategy(spy, allowed):
    """module_02a momentum target ANDed with the VIX gate (long/flat)."""
    base = momentum_strategy("SPY", spy, INITIAL_CAPITAL, CAPITAL_FRACTION)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        tgt = base(history, idx)
        if date in allowed.index and not bool(allowed.loc[date]):
            return 0
        return int(tgt)

    return strategy


def _run(spy, strategy_func):
    eng = BacktestEngine(INITIAL_CAPITAL, COMMISSION, SLIPPAGE)
    eng.run(spy, strategy_func, warmup_periods=WARMUP)
    m = eng.calculate_metrics()
    return {
        "sharpe_ratio": m["sharpe_ratio"],
        "max_drawdown": m["max_drawdown"],
        "calmar_ratio": m["calmar_ratio"],
        "annualised_return": m["annualised_return"],
        "total_return": m["total_return"],
        "num_trades": m["num_trades"],
        "final_equity": m["final_equity"],
    }


def run():
    spy = load("SPY")                    # 2024+ stripped by data_loader
    spy = spy.sort_index()
    vix = load_vix()                     # 2024+ stripped by load_vix

    results = {}

    # Benchmarks
    results["spy_buy_hold"] = _run(spy, _buyhold_strategy(spy))
    results["momentum_02a"] = _run(spy, momentum_strategy("SPY", spy, INITIAL_CAPITAL, CAPITAL_FRACTION))

    # VIX-gated overlays
    results["vix_gated_buy_hold"] = {}
    results["momentum_02a_vix"] = {}
    for thr in THRESHOLDS:
        allowed = _vix_gate(spy.index, vix, thr)
        results["vix_gated_buy_hold"][str(thr)] = _run(spy, _buyhold_strategy(spy, allowed))
        results["momentum_02a_vix"][str(thr)] = _run(spy, _momentum_vix_strategy(spy, allowed))

    out = {
        "module": "module_33_vol_regime",
        "method": (
            "VIX volatility-regime ON/OFF overlay (LONG/FLAT). (a) SPY buy&hold but "
            "FLAT when VIX[t-1] > threshold; (b) module_02a 12-1 momentum on SPY ANDed "
            "with the same VIX filter. Thresholds 20/25/30 all reported (trying several "
            "and keeping the best = data-snooping). Benchmarks: plain SPY buy&hold and "
            "plain module_02a. Same BacktestEngine(100000, 0.001, 0.0005), warmup 252. "
            "VIX gate uses VIX.shift(1); momentum target already shift(1)'d (no look-ahead)."
        ),
        "params": {
            "initial_capital": INITIAL_CAPITAL,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "warmup": WARMUP,
            "thresholds": THRESHOLDS,
            "capital_fraction": CAPITAL_FRACTION,
        },
        "spy_date_range": [str(spy.index[0].date()), str(spy.index[-1].date())],
        "spy_n_days": int(len(spy)),
        "vix_date_range": [str(vix.index[0].date()), str(vix.index[-1].date())],
        "results": results,
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    return out


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
