"""
module_24_pairs.py — Pairs trading via cointegration (statistical arbitrage).

The locked BacktestEngine is single-ticker LONG/FLAT only — it cannot hold a
long/short spread — so this module deliberately does NOT use it. Instead each
pair's daily strategy RETURN STREAM is built by hand and scored with the same
metric definitions used everywhere else (modules.portfolio_engine.metrics_from_returns).

Method (per pair A/B):
    1. Cointegration test: statsmodels.tsa.stattools.coint(A, B) -> p-value.
    2. Hedge ratio beta: OLS of A on B (with intercept).
    3. Spread = A - beta*B.
    4. Rolling z-score of the spread: (spread - mean_60) / std_60, then .shift(1)
       so the signal at bar t uses only information through t-1 (no look-ahead).
    5. Signal (position pos in {-1, 0, +1}, hold-until-exit / forward-filled):
         z > +2.0  -> pos = -1  (spread rich: short A / long B)
         z < -2.0  -> pos = +1  (spread cheap: long A / short B)
         |z| < 0.5 -> pos =  0  (exit, spread reverted)
         otherwise -> hold prior position.

Return construction (documented, dollar-neutral DAILY SIMPLE return):
    The z-score above (on the cointegration spread *level*) only decides WHEN to
    be long/short the spread. The P&L itself is the return of a dollar-neutral
    long/short book, so it is a well-scaled simple return safe to compound:

        spread_ret_t = 0.5 * r_A_t  -  0.5 * r_B_t

    where r_A, r_B are the two legs' daily simple returns. The book is long half
    its capital in A and short half in B (gross exposure = 1, net = 0), i.e. a
    dollar-neutral pair. pos in {-1, 0, +1} flips which side is long:
    pos=+1 is long-spread (long A / short B), pos=-1 is short-spread.

    Earlier drafts used the change in the *standardised* spread (spread/sigma) as
    the P&L; that is a sigma-denominated additive quantity whose daily values
    reach +/-7, so (1 + ret) goes negative and compounding metrics break. The
    dollar-neutral leg-return spread above (daily std ~1%) is the correct simple
    return to feed metrics_from_returns. NOTE: this construction ignores the OLS
    hedge ratio beta in the *sizing* of the P&L (it sizes both legs at 0.5);
    beta is still reported and still defines the spread used for the z-score
    signal. A 50/50 dollar-neutral book is the standard conservative sizing and
    keeps the return stream bounded and comparable to the other modules.

    The strategy's gross daily return is the prior day's position applied to the
    spread return; costs are charged on turnover (each leg-change ~0.0015 =
    commission+slippage per leg change, matching the engine's 0.1%+0.05%):

        net_t = pos_{t-1} * spread_ret_t  -  0.0015 * |pos_t - pos_{t-1}|

    pos is shifted into pos_{t-1} for the P&L term so no look-ahead is possible.
    net_t is fed straight to modules.portfolio_engine.metrics_from_returns,
    consistent with how the portfolio engine scores any daily return series.
"""

import os
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import coint

from modules.portfolio_engine import metrics_from_returns

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PAIRS = [
    ("KO", "PEP"),
    ("F", "GM"),
    ("WMT", "TGT"),
    ("JPM", "BAC"),
    ("XOM", "CVX"),
    ("AAPL", "MSFT"),
    ("UPS", "FDX"),
    ("HD", "LOW"),
]

START = "2005-01-01"
END = "2023-12-31"          # yfinance end is exclusive-ish; holdout stripped explicitly below
HOLDOUT_START = "2024-01-01"

Z_WINDOW = 60
ENTRY_Z = 2.0
EXIT_Z = 0.5
COST_PER_LEGCHANGE = 0.0015   # commission + slippage per leg change

_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
_RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_24.json"
)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def load_close(ticker: str) -> pd.Series:
    """Daily adjusted-close for ticker, holdout (>= 2024-01-01) stripped.

    Reads data/<TICKER>.parquet if present (matching data_loader format:
    columns Close/High/Low/Open/Volume, DatetimeIndex named 'Date').
    Otherwise downloads 2005-2023 via yfinance auto_adjust and caches it.
    """
    os.makedirs(_DATA_DIR, exist_ok=True)
    path = os.path.join(_DATA_DIR, f"{ticker.upper()}.parquet")

    if os.path.exists(path):
        df = pd.read_parquet(path)
        print(f"[module_24] {ticker}: {len(df):,} rows from cache")
    else:
        import yfinance as yf
        print(f"[module_24] Downloading {ticker} ({START}..{END})...")
        df = yf.download(ticker, start=START, end=END, auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df.empty:
            raise ValueError(f"No data returned for ticker '{ticker}'")
        df.index.name = "Date"
        df.to_parquet(path)
        print(f"[module_24] Saved {len(df):,} rows to {path}")

    df = df[df.index < HOLDOUT_START]
    return df["Close"].rename(ticker)


# ---------------------------------------------------------------------------
# Pair strategy
# ---------------------------------------------------------------------------

def run_pair(a: str, b: str):
    """Build the daily net-return stream for one cointegration pair.

    Returns (metrics_dict, net_returns_series, extra_dict) where extra_dict
    holds coint_pvalue, hedge_ratio_beta, num_round_trips.
    """
    ca = load_close(a)
    cb = load_close(b)
    df = pd.concat([ca, cb], axis=1, sort=True).dropna()
    if len(df) < Z_WINDOW + 5:
        raise ValueError(f"Not enough overlapping data for {a}/{b}: {len(df)} rows")

    A = df[a]
    B = df[b]

    # 1. Cointegration p-value (Engle-Granger)
    _, pvalue, _ = coint(A, B)

    # 2. Hedge ratio via OLS (A on B, with intercept)
    X = sm.add_constant(B)
    beta = float(sm.OLS(A, X).fit().params[b])

    # 3. Spread
    spread = A - beta * B

    # 4. Rolling z-score, shifted to avoid look-ahead
    mean = spread.rolling(Z_WINDOW).mean()
    std = spread.rolling(Z_WINDOW).std()
    z = ((spread - mean) / std.replace(0, np.nan)).shift(1)

    # 5. Position: hold-until-exit (forward-filled state machine), pos in {-1,0,+1}
    state = pd.Series(np.nan, index=df.index)
    state[z > ENTRY_Z] = -1.0     # spread rich -> short A / long B
    state[z < -ENTRY_Z] = 1.0     # spread cheap -> long A / short B
    state[z.abs() < EXIT_Z] = 0.0
    pos = state.ffill().fillna(0.0)

    # Dollar-neutral spread return: long half book A, short half book B.
    spread_ret = (0.5 * A.pct_change() - 0.5 * B.pct_change()).fillna(0.0)

    pos_prev = pos.shift(1).fillna(0.0)
    turnover = (pos - pos_prev).abs()
    gross = pos_prev * spread_ret
    net = (gross - COST_PER_LEGCHANGE * turnover).fillna(0.0)

    # Round-trips: count entries from flat into a position (0 -> +/-1).
    entered = ((pos != 0) & (pos_prev == 0)).sum()
    num_round_trips = int(entered)

    metrics = metrics_from_returns(net)
    extra = {
        "coint_pvalue": round(float(pvalue), 4),
        "hedge_ratio_beta": round(beta, 4),
        "num_round_trips": num_round_trips,
        "n_days": int(len(df)),
        "start": str(df.index[0].date()),
        "end": str(df.index[-1].date()),
    }
    return metrics, net, extra


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def run_all():
    per_pair = {}
    streams = {}
    errors = {}

    for a, b in PAIRS:
        name = f"{a}/{b}"
        try:
            metrics, net, extra = run_pair(a, b)
            per_pair[name] = {**metrics, **extra}
            streams[name] = net
            print(
                f"[module_24] {name}: coint_p={extra['coint_pvalue']} "
                f"sharpe={metrics['sharpe_ratio']} total_ret={metrics['total_return']} "
                f"rt={extra['num_round_trips']}"
            )
        except Exception as e:
            errors[name] = f"{type(e).__name__}: {e}"
            print(f"[module_24] {name} FAILED: {errors[name]}")

    portfolio = None
    if streams:
        # Equal-weight portfolio: align on common dates, average the daily net returns.
        rets = pd.DataFrame(streams).dropna(how="all").fillna(0.0)
        port_ret = rets.mean(axis=1)
        portfolio = {
            **metrics_from_returns(port_ret),
            "n_pairs": int(rets.shape[1]),
            "n_days": int(len(rets)),
            "start": str(rets.index[0].date()),
            "end": str(rets.index[-1].date()),
        }

    result = {
        "config": {
            "z_window": Z_WINDOW,
            "entry_z": ENTRY_Z,
            "exit_z": EXIT_Z,
            "cost_per_legchange": COST_PER_LEGCHANGE,
            "start": START,
            "holdout_start": HOLDOUT_START,
        },
        "pairs": per_pair,
        "portfolio_equal_weight": portfolio,
        "errors": errors,
    }

    os.makedirs(os.path.dirname(_RESULTS_PATH), exist_ok=True)
    with open(_RESULTS_PATH, "w") as f:
        json.dump(result, f, indent=2)
    print(f"[module_24] Saved results to {_RESULTS_PATH}")
    return result


if __name__ == "__main__":
    run_all()
