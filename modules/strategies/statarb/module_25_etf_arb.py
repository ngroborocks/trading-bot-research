"""
module_25_etf_arb.py — ETF-vs-constituents statistical arbitrage (SPY vs basket).

This is NOT run through BacktestEngine (which is single-ticker long/flat). Instead
it builds a daily RETURN STREAM for a dollar-neutral convergence trade and scores it
with modules.portfolio_engine.metrics_from_returns.

-------------------------------------------------------------------------------
IDEA
-------------------------------------------------------------------------------
SPY tracks the S&P 500. A basket of the largest SPY holdings should move closely
with SPY. If the (log) prices of SPY and the basket diverge, mean reversion of the
spread is a candidate convergence trade: short the rich leg, long the cheap leg,
dollar-neutral, betting the spread reverts.

-------------------------------------------------------------------------------
DATA
-------------------------------------------------------------------------------
- Daily adjusted close (yfinance auto_adjust=True via data_loader.load), cached to
  data/{TICKER}.parquet. We restrict to 2010-01-01 .. 2023-12-31 and strip >=2024
  (the hold-out is never touched).
- Basket = top-10 SPY holdings by *current* (2024-era) weight:
      AAPL, MSFT, NVDA, AMZN, META, GOOGL, GOOG, BRK-B, LLY, AVGO
  KNOWN LIMITATION (constituent drift): these are the *present-day* mega-caps. In
  2010 the top holdings were different (e.g. XOM, GE, AAPL much smaller; NVDA/AVGO/
  META/LLY tiny or not public). Using a fixed current list back-projects today's
  winners onto the past — a survivorship / look-ahead-in-selection bias. Treat the
  early-sample results with suspicion.

-------------------------------------------------------------------------------
BASKET INDEX
-------------------------------------------------------------------------------
Equal-weight (rebalanced-daily) basket: each day the basket return is the simple
mean of the 10 constituent daily returns; the basket *index* is the cumulative
product of those returns, normalised to start at 1.0. Equal weight is used as a
transparent cap-proxy (we have no reliable historical weight series). META, AVGO,
LLY etc. start later than 2010; a constituent only enters the average once it has
price history (the daily mean is taken over available names), so the basket is
defined across the whole window.

-------------------------------------------------------------------------------
SIGNAL
-------------------------------------------------------------------------------
- spread_t = log(SPY_index_t) - log(basket_index_t)   (both start at 1.0 -> spread starts at 0)
- z_t = (spread_t - rolling_mean_60(spread)) / rolling_std_60(spread), using shift(1)
  so the z-score at bar t uses only data through t-1 (no look-ahead).
- ENTRY |z| > 2 :  z > +2  => SPY rich vs basket => SHORT spread (short SPY / long basket) => pos = -1
                   z < -2  => SPY cheap vs basket => LONG  spread (long SPY / short basket) => pos = +1
- EXIT  |z| < 0.5 => pos = 0. Otherwise hold prior position. pos in {-1, 0, +1}.

-------------------------------------------------------------------------------
RETURN CONSTRUCTION (dollar-neutral)
-------------------------------------------------------------------------------
The spread leg is "long SPY, short basket" (one unit each side, dollar-neutral).
A +1 position earns the spread's daily P&L; a -1 position earns its negative:

    spread_pnl_t = spy_ret_t - basket_ret_t          (long-spread daily return, $-neutral)
    gross_t      = pos_{t-1} * spread_pnl_t           (pos shifted: trade on prior signal)
    cost_t       = 0.0015 * |pos_t - pos_{t-1}|       (turnover cost, 15 bps per unit traded)
    net_t        = gross_t - cost_t

pos is shifted by 1 bar before being applied to returns (no look-ahead). Costs are
charged on the day the position changes (|pos change| over both legs is captured by
the 0.0015 per-unit rate; flipping -1->+1 trades 2 units => 30 bps, as intended for
a two-sided dollar-neutral book).

Cointegration is reported via statsmodels.tsa.stattools.coint (Engle-Granger) on the
two log-price index levels.
"""

import json
import os

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint

from modules.data_loader import load
from modules.portfolio_engine import metrics_from_returns

# Top-10 SPY holdings by *current* weight (documented limitation: constituent drift).
BASKET = ["AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "GOOG", "BRK-B", "LLY", "AVGO"]
ETF = "SPY"

START = "2010-01-01"
END = "2023-12-31"            # strict in-sample end; >=2024 is the hold-out

Z_WINDOW = 60
ENTRY_Z = 2.0
EXIT_Z = 0.5
COST_PER_UNIT = 0.0015        # 15 bps per unit of |position change|

_RESULTS = os.path.join(os.path.dirname(__file__), "..", "..", "..", "results", "module_25.json")


def _adj_close(ticker: str) -> pd.Series:
    """Adjusted close (auto_adjust) for ticker, in-sample window only, holdout stripped."""
    df = load(ticker)                      # include_holdout=False -> strips >=2024-01-01
    s = df["Close"].copy()
    s = s[(s.index >= START) & (s.index <= END)]
    s.name = ticker
    return s


def build_panel():
    """Return (spy_index, basket_index) as cumulative-return indices starting at 1.0,
    aligned on common trading days within [START, END]."""
    spy = _adj_close(ETF)
    legs = {t: _adj_close(t) for t in BASKET}

    # Align all on SPY's trading calendar.
    prices = pd.DataFrame({ETF: spy})
    for t, s in legs.items():
        prices[t] = s
    prices = prices.reindex(spy.index)     # SPY calendar

    spy_ret = prices[ETF].pct_change()
    # Equal-weight basket: mean of available constituent returns each day.
    leg_rets = prices[BASKET].pct_change()
    basket_ret = leg_rets.mean(axis=1, skipna=True)

    # Cumulative-return indices, both normalised to 1.0 at the first valid bar.
    spy_index = (1.0 + spy_ret.fillna(0.0)).cumprod()
    basket_index = (1.0 + basket_ret.fillna(0.0)).cumprod()
    spy_index.name, basket_index.name = "spy_index", "basket_index"
    return spy_index, basket_index, spy_ret, basket_ret


def run():
    spy_index, basket_index, spy_ret, basket_ret = build_panel()

    log_spy = np.log(spy_index)
    log_bskt = np.log(basket_index)
    spread = (log_spy - log_bskt).rename("spread")

    # Rolling z-score with shift(1) -> uses only info through t-1.
    mu = spread.rolling(Z_WINDOW).mean()
    sd = spread.rolling(Z_WINDOW).std()
    z = ((spread - mu) / sd.replace(0, np.nan)).shift(1)

    # Position state machine: enter on |z|>2, exit on |z|<0.5, else hold. {-1,0,+1}.
    pos = pd.Series(np.nan, index=spread.index, dtype="float64")
    pos[z > ENTRY_Z] = -1.0     # SPY rich  -> short spread
    pos[z < -ENTRY_Z] = 1.0     # SPY cheap -> long spread
    pos[z.abs() < EXIT_Z] = 0.0
    pos = pos.ffill().fillna(0.0)

    # Long-spread daily return (long SPY, short basket; dollar-neutral, 1 unit/side).
    spread_pnl = (spy_ret - basket_ret).fillna(0.0)

    # Apply prior-bar position (no look-ahead) and turnover costs.
    pos_lag = pos.shift(1).fillna(0.0)
    gross = pos_lag * spread_pnl
    turnover = (pos - pos.shift(1).fillna(0.0)).abs()
    cost = COST_PER_UNIT * turnover
    net = (gross - cost).rename("net_return")

    # Drop the warm-up region where z is undefined (no trading possible).
    valid = z.notna()
    net = net[valid]
    pos_valid = pos[valid]

    # Round-trips: a round-trip = entering a non-zero position then returning to 0.
    entries = ((pos_valid != 0) & (pos_valid.shift(1).fillna(0.0) == 0)).sum()
    round_trips = int(entries)

    m = metrics_from_returns(net)

    # Cointegration (Engle-Granger) on the two log-price index levels, full in-sample.
    cval = pd.concat([log_spy, log_bskt], axis=1).dropna()
    coint_t, coint_p, _ = coint(cval.iloc[:, 0], cval.iloc[:, 1])

    days_in_pos = int((pos_valid != 0).sum())
    result = {
        "module": "module_25_etf_arb",
        "description": "ETF (SPY) vs top-10-constituents basket convergence (dollar-neutral, z-score)",
        "etf": ETF,
        "basket": BASKET,
        "basket_weighting": "equal-weight (cap-proxy), daily rebalanced",
        "window": {"start": str(net.index[0].date()), "end": str(net.index[-1].date()),
                   "n_days": int(len(net))},
        "params": {"z_window": Z_WINDOW, "entry_z": ENTRY_Z, "exit_z": EXIT_Z,
                   "cost_per_unit": COST_PER_UNIT},
        "spread_metrics": {
            "sharpe_ratio": m["sharpe_ratio"],
            "calmar_ratio": m["calmar_ratio"],
            "max_drawdown": m["max_drawdown"],
            "total_return": m["total_return"],
            "annualised_return": m["annualised_return"],
            "round_trips": round_trips,
            "days_in_position": days_in_pos,
        },
        "cointegration": {
            "method": "Engle-Granger (statsmodels.tsa.stattools.coint) on log-price indices",
            "t_stat": round(float(coint_t), 4),
            "p_value": round(float(coint_p), 6),
        },
        "caveats": [
            "Basket uses CURRENT top-10 weights; historical constituents drift "
            "(survivorship/selection bias, esp. pre-2015).",
            "Equal weight is a cap-proxy; no reliable historical weight series used.",
            "Costs charged at 15 bps per unit of position change (both legs).",
        ],
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        json.dump(result, f, indent=2)

    return result, net, z, pos


if __name__ == "__main__":
    res, _, _, _ = run()
    print(json.dumps(res, indent=2))
