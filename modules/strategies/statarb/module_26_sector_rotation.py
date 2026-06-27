"""
module_26_sector_rotation.py — sector-ETF momentum rotation (LONG-ONLY).

Method (cross-sectional momentum, monthly rebalanced):
    At each month-end, rank the 11 SPDR sector ETFs by trailing 3-month
    (63 trading day) return. Hold the TOP 3 equal-weight (1/3 each) for the
    next month. Rebalance monthly.

Long-only, so we skip BacktestEngine and build the daily RETURN STREAM directly,
scoring it with portfolio_engine.metrics_from_returns (same metric definitions
as the locked engine). Costs are charged on monthly turnover only:
    cost_t = 0.0015 * sum(|w_t - w_{t-1}|)   on each rebalance date.

No look-ahead: the weight set chosen at a month-end is shifted forward one bar
before being multiplied into next-day returns, and ranking uses only data up to
and including the decision date.

Survivorship / start-date note: XLRE began trading 2015-10, XLC 2018-06. Before
an ETF exists it is simply excluded from that month's ranking (we rank only the
ETFs with a full 63-day trailing window available on the decision date).
"""

import json
import os

import numpy as np
import pandas as pd

from modules.data_loader import load
from modules.portfolio_engine import metrics_from_returns

SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLU", "XLB", "XLI", "XLRE", "XLC"]
BENCHMARK = "SPY"

LOOKBACK = 63        # trailing 3 months (~63 trading days)
TOP_N = 3            # hold equal-weight top 3
COST_RATE = 0.0015   # per unit of turnover (|weight change|), charged on rebalance
START = "2000-01-01"
END = "2023-12-31"   # development period; 2024-2025 hold-out is excluded by load()

_RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "..", "results", "module_26.json")


def _adj_close_panel(tickers):
    """Daily adjusted-close panel for the given tickers, clipped to [START, END].

    data_loader.load() returns auto_adjusted prices (Close is adjusted) and
    strips the 2024+ hold-out by default. Missing early history stays as NaN so
    each ETF only contributes once it actually trades.
    """
    series = {}
    for t in tickers:
        df = load(t)                       # hold-out (2024+) stripped by default
        s = df["Close"].copy()
        s = s[(s.index >= START) & (s.index <= END)]
        series[t] = s
    panel = pd.DataFrame(series).sort_index()
    return panel


def _monthly_weights(prices):
    """Compute target weights (dates x sectors) chosen at each month-end.

    Returns a DataFrame indexed by month-end decision dates. Each row sums to 1
    (equal weight across the available top 3); rows are all-zero only if fewer
    than 1 ETF has a valid trailing window (does not happen here).
    """
    mom = prices / prices.shift(LOOKBACK) - 1.0     # trailing 63-day return per ETF
    # month-end decision dates = last available trading day of each month
    month_ends = prices.resample("ME").last().index
    month_ends = [d for d in month_ends if d in prices.index]

    rows = {}
    for d in month_ends:
        m = mom.loc[d].dropna()                     # only ETFs with a full window
        if m.empty:
            continue
        winners = m.sort_values(ascending=False).head(TOP_N).index
        w = pd.Series(0.0, index=prices.columns)
        if len(winners) > 0:
            w[winners] = 1.0 / len(winners)
        rows[d] = w
    weights = pd.DataFrame(rows).T
    return weights


def build_returns():
    """Build the daily rotation return stream (net of turnover costs) and SPY.

    Returns (rotation_returns, spy_returns, n_rebalances), all aligned by date.
    """
    prices = _adj_close_panel(SECTORS)
    daily_ret = prices.pct_change()

    decision_w = _monthly_weights(prices)           # weights set at each month-end

    # Hold each month-end's weights until the next decision date. Reindex the
    # decision-date weights onto every trading day by forward-fill, then shift(1)
    # so the weight applied to bar t's return was decided strictly before t.
    held = decision_w.reindex(daily_ret.index).ffill().fillna(0.0)
    applied = held.shift(1).fillna(0.0)

    gross = (applied * daily_ret).sum(axis=1)

    # Turnover cost: on each rebalance date, charge COST_RATE * sum(|Δweight|).
    # The new weights take effect the day after the decision (applied = held.shift1),
    # so the trade happens between consecutive distinct weight rows. We compute
    # turnover on the *applied* weights (what is actually held day to day).
    w_change = applied.diff().abs().sum(axis=1).fillna(0.0)
    # first day: cost of entering the initial position
    first_idx = applied.index[applied.abs().sum(axis=1) > 0]
    cost = w_change * COST_RATE
    if len(first_idx) > 0:
        f = first_idx[0]
        cost.loc[f] = applied.loc[f].abs().sum() * COST_RATE

    rotation = gross - cost

    # SPY buy & hold over the same date span
    spy = load(BENCHMARK)["Close"]
    spy = spy[(spy.index >= START) & (spy.index <= END)]
    spy_ret = spy.pct_change()

    # Align both streams to the rotation's investable window (first non-zero hold)
    start_date = applied.index[applied.abs().sum(axis=1) > 0]
    if len(start_date) > 0:
        s0 = start_date[0]
        rotation = rotation.loc[s0:]
        spy_ret = spy_ret.loc[s0:]

    common = rotation.index.intersection(spy_ret.index)
    rotation = rotation.loc[common].fillna(0.0)
    spy_ret = spy_ret.loc[common].fillna(0.0)

    n_rebalances = int(len(decision_w))
    return rotation, spy_ret, n_rebalances


def run():
    rotation, spy_ret, n_rebalances = build_returns()

    rot_metrics = metrics_from_returns(rotation)
    spy_metrics = metrics_from_returns(spy_ret)

    out = {
        "module": "module_26_sector_rotation",
        "method": (
            "Cross-sectional momentum: rank 11 SPDR sector ETFs by trailing 63-day "
            "return at each month-end; hold equal-weight top 3 next month; rebalance "
            "monthly. Long-only. Costs 0.0015 * monthly turnover. Weights shifted (no "
            "look-ahead)."
        ),
        "universe": SECTORS,
        "benchmark": BENCHMARK,
        "params": {
            "lookback_days": LOOKBACK,
            "top_n": TOP_N,
            "cost_rate": COST_RATE,
            "start": START,
            "end": END,
        },
        "n_days": int(len(rotation)),
        "date_range": [str(rotation.index[0].date()), str(rotation.index[-1].date())],
        "n_rebalances": n_rebalances,
        "rotation": rot_metrics,
        "spy_buy_hold": spy_metrics,
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    return out


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
