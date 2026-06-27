"""
module_27_basket.py — cointegrated 3-name baskets via the Johansen test.

This is NOT a single-ticker long/flat strategy, so it deliberately does NOT use
BacktestEngine. Instead it builds a market-neutral SPREAD and scores its daily
RETURN STREAM with modules.portfolio_engine.metrics_from_returns (the same metric
definitions used everywhere else in the repo).

Pipeline (per basket of 3 related tickers)
------------------------------------------
1. DATA: daily adjusted close (yfinance auto_adjust=True via data_loader.load,
   which caches Parquet and STRIPS the 2024+ hold-out by default). We further
   clip the start to 2010-01-01. Tickers are aligned on common trading days.

2. JOHANSEN TEST: run coint_johansen on the LOG-prices (det_order=0, k_ar_diff=1).
   A basket is "cointegrated" if the trace statistic for r=0 exceeds the 95%
   critical value (i.e. we reject "no cointegrating relationship").

3. SPREAD: take the FIRST cointegrating vector (largest eigenvalue, evec[:, 0]).
   The stationary spread is  spread_t = beta . log_price_t  (a linear combo of
   log prices). beta also defines the dollar-neutral weights below.

4. SIGNAL: rolling z-score of the spread over a 60-day window. z is computed from
   the trailing mean/std and then .shift(1) so the position at day t only uses
   information available at the close of day t-1 (NO LOOK-AHEAD).
       z_t = (spread_{t-1} - mean_{t-1}) / std_{t-1}
   Position sign (mean-reversion):
       enter SHORT spread when z > +2,  enter LONG spread when z < -2,
       exit (flat) when |z| < 0.5,  otherwise HOLD previous position.

5. WEIGHTS: dollar-neutral leg weights come from the cointegrating vector beta,
   scaled so the gross exposure sums to 1 ( w_i = beta_i / sum|beta_j| ). The
   signed, time-varying basket weight is  W_t = position_t * w  (a length-3
   vector per day). Because sum(beta) need not be 0 we additionally DEMEAN beta
   before scaling so the legs are cash/dollar neutral (sum of signed weights ~ 0).

6. RETURN CONSTRUCTION (documented):
   - r_i,t = simple daily return of leg i (close.pct_change()).
   - gross_t = sum_i  W_{i,t} * r_i,t                         (held position pnl)
   - turnover_t = sum_i | W_{i,t} - W_{i,t-1} |               (L1 change in weights)
   - cost_t = 0.0015 * turnover_t                             (15 bps on turnover)
   - net_t = gross_t - cost_t
   W_t is already shifted (it is built from the shifted z-score and the previous
   position), so gross_t uses today's return against yesterday-decided weights.

7. SCORING: metrics_from_returns(net_t) -> Sharpe / Calmar / maxDD / total_return.

Run module_27 (writes results/module_27.json):
    venv/Scripts/python.exe -m modules.strategies.statarb.module_27_basket
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.vector_ar.vecm import coint_johansen

from modules.data_loader import load
from modules.portfolio_engine import metrics_from_returns

# --- fixed parameters ------------------------------------------------------
START = "2010-01-01"            # hold-out (>=2024) already stripped by load()
Z_WINDOW = 60
ENTRY_Z = 2.0
EXIT_Z = 0.5
COST_PER_TURNOVER = 0.0015      # 15 bps on |position change|, per the brief

# candidate baskets: 3 related names each
BASKETS = {
    "energy":    ["XOM", "CVX", "COP"],
    "banks":     ["JPM", "BAC", "C"],
    "beverages": ["KO", "PEP", "MNST"],
}


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------

def load_basket(tickers):
    """Aligned daily adjusted-close DataFrame (columns=tickers), 2010..2023."""
    cols = {}
    for t in tickers:
        df = load(t)                       # auto_adjust=True, strips >=2024
        cols[t] = df["Close"]
    prices = pd.DataFrame(cols).dropna(how="any")
    prices = prices[prices.index >= START]
    return prices


# ---------------------------------------------------------------------------
# Johansen
# ---------------------------------------------------------------------------

def johansen_r0(log_prices):
    """Run the Johansen test; return (trace_stat_r0, crit95_r0, first_evec).

    det_order=0  (constant inside the cointegrating relation, no trend)
    k_ar_diff=1  (one lagged difference)
    The r=0 row tests H0: no cointegration. Reject -> at least one relationship.
    cvt columns are the [90%, 95%, 99%] critical values; we use 95% (index 1).
    """
    res = coint_johansen(log_prices.values, det_order=0, k_ar_diff=1)
    trace_stat = float(np.real(res.lr1[0]))     # trace statistic, r=0
    crit95 = float(res.cvt[0, 1])               # 95% critical value, r=0
    # evec can be returned with a complex dtype (zero imaginary part); take real.
    first_evec = np.real(res.evec[:, 0])        # cointegrating vector w/ largest eig
    return trace_stat, crit95, first_evec


# ---------------------------------------------------------------------------
# spread -> signal -> dollar-neutral weights -> return stream
# ---------------------------------------------------------------------------

def build_returns(prices, beta):
    """Construct the cost-adjusted daily NET return stream of the basket spread.

    Returns (net_returns, gross_returns, diagnostics dict).
    """
    log_prices = np.log(prices)

    # --- spread from the cointegrating vector --------------------------------
    spread = log_prices.values @ beta
    spread = pd.Series(spread, index=prices.index, name="spread")

    # --- rolling z-score, shifted (no look-ahead) ----------------------------
    mu = spread.rolling(Z_WINDOW).mean()
    sd = spread.rolling(Z_WINDOW).std()
    z = ((spread - mu) / sd).shift(1)       # position at t uses info up to t-1

    # --- position on the spread (mean reversion), with hysteresis ------------
    # +1 = long spread, -1 = short spread, 0 = flat. Hold between bands.
    pos = pd.Series(0.0, index=prices.index)
    cur = 0.0
    for i, zv in enumerate(z.values):
        if np.isnan(zv):
            cur = 0.0
        elif zv > ENTRY_Z:
            cur = -1.0                      # spread rich -> short it
        elif zv < -ENTRY_Z:
            cur = 1.0                       # spread cheap -> long it
        elif abs(zv) < EXIT_Z:
            cur = 0.0                       # reverted -> flat
        # else: hold previous cur
        pos.iloc[i] = cur

    # --- dollar-neutral leg weights from beta --------------------------------
    # demean so legs net to ~0 dollar exposure, then scale to gross = 1.
    w = beta - beta.mean()
    gross = np.abs(w).sum()
    w = w / gross if gross > 0 else w * 0.0   # length-3 unit-gross weight vector

    # signed, time-varying basket weights: W_{i,t} = pos_t * w_i
    W = pd.DataFrame(np.outer(pos.values, w), index=prices.index, columns=prices.columns)

    # --- return construction -------------------------------------------------
    leg_ret = prices.pct_change().fillna(0.0)                 # simple daily returns
    gross_ret = (W * leg_ret).sum(axis=1)                     # held-position pnl
    turnover = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    cost = COST_PER_TURNOVER * turnover
    net_ret = (gross_ret - cost).fillna(0.0)

    diag = {
        "n_days": int(len(net_ret)),
        "start": str(prices.index[0].date()),
        "end": str(prices.index[-1].date()),
        "weights": {t: round(float(v), 4) for t, v in zip(prices.columns, w)},
        "avg_daily_turnover": round(float(turnover.mean()), 5),
        "pct_days_in_position": round(float((pos != 0).mean()), 4),
        "n_round_trips": int((pos.diff().abs() > 0).sum()),
    }
    return net_ret, gross_ret.fillna(0.0), diag


# ---------------------------------------------------------------------------
# driver
# ---------------------------------------------------------------------------

def run_basket(name, tickers):
    prices = load_basket(tickers)
    log_prices = np.log(prices)

    trace_stat, crit95, first_evec = johansen_r0(log_prices)
    cointegrated = trace_stat > crit95
    beta = pd.Series(first_evec, index=prices.columns)

    net_ret, gross_ret, diag = build_returns(prices, beta)

    out = {
        "tickers": tickers,
        "johansen": {
            "trace_stat_r0": round(trace_stat, 4),
            "crit_95_r0": round(crit95, 4),
            "cointegrated_95": bool(cointegrated),
            "first_cointegrating_vector": {t: round(float(v), 4)
                                           for t, v in zip(prices.columns, first_evec)},
        },
        "metrics_net": metrics_from_returns(net_ret),
        "metrics_gross_no_cost": metrics_from_returns(gross_ret),
        "diagnostics": diag,
    }
    return out


def main():
    results = {}
    print(f"{'basket':12s} {'coint?':7s} {'trace':>9s} {'crit95':>9s} "
          f"{'sharpe':>7s} {'calmar':>7s} {'maxDD':>8s} {'totRet':>9s}")
    print("-" * 80)
    for name, tickers in BASKETS.items():
        res = run_basket(name, tickers)
        results[name] = res
        j = res["johansen"]
        m = res["metrics_net"]
        print(f"{name:12s} {str(j['cointegrated_95']):7s} "
              f"{j['trace_stat_r0']:>9.3f} {j['crit_95_r0']:>9.3f} "
              f"{m['sharpe_ratio']:>7.3f} {m['calmar_ratio']:>7.3f} "
              f"{m['max_drawdown']:>8.2%} {m['total_return']:>9.2%}")

    out_path = Path("results/module_27.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nResults saved -> {out_path}")
    return results


if __name__ == "__main__":
    main()
