"""
module_32_calendar.py — Calendar effects / seasonality on SPY daily returns.

Question: are well-known calendar "anomalies" present in SPY's daily returns,
and is any of them strong enough to beat plain buy&hold after costs?

Four effects are measured on SPY close-to-close daily returns (1993-2023,
hold-out 2024+ stripped by data_loader). For each we split returns into an
IN-group (days that belong to the effect) and an OUT-group (everything else)
and run a two-sample Welch t-test (scipy.stats.ttest_ind, equal_var=False):

  (1) Day-of-week     — mean return for Mon..Fri (each weekday vs the rest).
  (2) Month-of-year   — mean return per calendar month; plus two named
                        composites: "January effect" (Jan vs rest) and
                        "Sell in May" (May-Oct vs Nov-Apr).
  (3) Turn-of-month   — the last trading day of a month + the first 3 trading
                        days of the next month (the "TOM window") vs all other
                        days.
  (4) FOMC drift      — the scheduled-FOMC-announcement day, and the day before
                        it (Lucca-Moench style "pre-FOMC drift"), vs all other
                        days. FOMC dates are HARDCODED below (scheduled meetings
                        2000-2023, statement-release day = final meeting day,
                        sourced from federalreserve.gov historical calendars).

Then a simple LONG/FLAT calendar strategy is backtested through the shared
BacktestEngine and compared to SPY buy&hold:

    long during the turn-of-month window, flat otherwise.

No look-ahead: TOM/weekday/month membership of a date is a pure calendar fact
knowable in advance, so the strategy may decide bar t's target from bar t's
own date (exactly as module_33's buy&hold does). Returns used for the
statistical tests are realised close-to-close returns; no future data feeds a
decision.

HONESTY CAVEAT: calendar anomalies are among the most heavily data-mined
results in finance. Many were "discovered" in-sample and have decayed or
vanished out-of-sample after publication (Sullivan/Timmermann/White 2001;
McLean & Pontiff 2016). Treat any in-sample significance here as a weak prior,
not a tradeable edge. P-values are unadjusted for the many effects examined.
"""

import json
import math
import os

import numpy as np
import pandas as pd
from scipy import stats

from modules.data_loader import load
from modules.backtest_engine import BacktestEngine

_RESULTS = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_32.json"
)

INITIAL_CAPITAL = 100_000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 30
CAPITAL_FRACTION = 0.95

# Turn-of-month window definition: last trading day of month + first N of next.
TOM_LEAD_DAYS = 3          # first 3 trading days of the new month
# (the last trading day of the prior month is always included)

# ---------------------------------------------------------------------------
# FOMC scheduled-announcement dates, 2000-2023.
# Each date is the FINAL day of the scheduled FOMC meeting = the day the policy
# statement is released (~2:00pm ET). SCHEDULED meetings only (~8/yr); the
# unscheduled/intermeeting emergency actions (e.g. 2001-01-03, 2008-01-22,
# 2008-10-08, 2020-03-03, 2020-03-15) are deliberately EXCLUDED so this measures
# the standard *scheduled-announcement* drift, not crisis-response moves.
# Source: Federal Reserve historical FOMC calendars (federalreserve.gov),
# cross-checked against the FOMC meeting-calendars page for 2021-2023.
# ---------------------------------------------------------------------------
FOMC_DATES = [
    # 2000
    "2000-02-02", "2000-03-21", "2000-05-16", "2000-06-28",
    "2000-08-22", "2000-10-03", "2000-11-15", "2000-12-19",
    # 2001 (scheduled only)
    "2001-01-31", "2001-03-20", "2001-05-15", "2001-06-27",
    "2001-08-21", "2001-10-02", "2001-11-06", "2001-12-11",
    # 2002
    "2002-01-30", "2002-03-19", "2002-05-07", "2002-06-26",
    "2002-08-13", "2002-09-24", "2002-11-06", "2002-12-10",
    # 2003
    "2003-01-29", "2003-03-18", "2003-05-06", "2003-06-25",
    "2003-08-12", "2003-09-16", "2003-10-28", "2003-12-09",
    # 2004
    "2004-01-28", "2004-03-16", "2004-05-04", "2004-06-30",
    "2004-08-10", "2004-09-21", "2004-11-10", "2004-12-14",
    # 2005
    "2005-02-02", "2005-03-22", "2005-05-03", "2005-06-30",
    "2005-08-09", "2005-09-20", "2005-11-01", "2005-12-13",
    # 2006
    "2006-01-31", "2006-03-28", "2006-05-10", "2006-06-29",
    "2006-08-08", "2006-09-20", "2006-10-25", "2006-12-12",
    # 2007
    "2007-01-31", "2007-03-21", "2007-05-09", "2007-06-28",
    "2007-08-07", "2007-09-18", "2007-10-31", "2007-12-11",
    # 2008 (scheduled only)
    "2008-01-30", "2008-03-18", "2008-04-30", "2008-06-25",
    "2008-08-05", "2008-09-16", "2008-10-29", "2008-12-16",
    # 2009
    "2009-01-28", "2009-03-18", "2009-04-29", "2009-06-24",
    "2009-08-12", "2009-09-23", "2009-11-04", "2009-12-16",
    # 2010
    "2010-01-27", "2010-03-16", "2010-04-28", "2010-06-23",
    "2010-08-10", "2010-09-21", "2010-11-03", "2010-12-14",
    # 2011
    "2011-01-26", "2011-03-15", "2011-04-27", "2011-06-22",
    "2011-08-09", "2011-09-21", "2011-11-02", "2011-12-13",
    # 2012
    "2012-01-25", "2012-03-13", "2012-04-25", "2012-06-20",
    "2012-08-01", "2012-09-13", "2012-10-24", "2012-12-12",
    # 2013
    "2013-01-30", "2013-03-20", "2013-05-01", "2013-06-19",
    "2013-07-31", "2013-09-18", "2013-10-30", "2013-12-18",
    # 2014
    "2014-01-29", "2014-03-19", "2014-04-30", "2014-06-18",
    "2014-07-30", "2014-09-17", "2014-10-29", "2014-12-17",
    # 2015
    "2015-01-28", "2015-03-18", "2015-04-29", "2015-06-17",
    "2015-07-29", "2015-09-17", "2015-10-28", "2015-12-16",
    # 2016
    "2016-01-27", "2016-03-16", "2016-04-27", "2016-06-15",
    "2016-07-27", "2016-09-21", "2016-11-02", "2016-12-14",
    # 2017
    "2017-02-01", "2017-03-15", "2017-05-03", "2017-06-14",
    "2017-07-26", "2017-09-20", "2017-11-01", "2017-12-13",
    # 2018
    "2018-01-31", "2018-03-21", "2018-05-02", "2018-06-13",
    "2018-08-01", "2018-09-26", "2018-11-08", "2018-12-19",
    # 2019
    "2019-01-30", "2019-03-20", "2019-05-01", "2019-06-19",
    "2019-07-31", "2019-09-18", "2019-10-30", "2019-12-11",
    # 2020 (scheduled only; March emergency cuts excluded)
    "2020-01-29", "2020-04-29", "2020-06-10", "2020-07-29",
    "2020-09-16", "2020-11-05", "2020-12-16",
    # 2021
    "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16",
    "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15",
    # 2022
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15",
    "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14",
    # 2023
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14",
    "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
]


# ---------------------------------------------------------------------------
# Returns + calendar membership
# ---------------------------------------------------------------------------

def _daily_returns(spy: pd.DataFrame) -> pd.Series:
    """Close-to-close daily simple returns, index = trading dates."""
    return spy["Close"].pct_change().dropna()


def _tom_membership(index: pd.DatetimeIndex, lead_days: int = TOM_LEAD_DAYS) -> pd.Series:
    """Boolean Series: True on turn-of-month days.

    A TOM day = the last trading day of any month OR one of the first
    `lead_days` trading days of any month. Computed purely from the trading
    calendar in `index` (no price information).
    """
    idx = pd.DatetimeIndex(index)
    s = pd.Series(False, index=idx)
    ym = idx.to_period("M")

    # First `lead_days` trading days of each month.
    rank_in_month = pd.Series(1, index=idx).groupby(ym).cumsum()
    s |= (rank_in_month <= lead_days).values

    # Last trading day of each month.
    rank_from_end = pd.Series(1, index=idx[::-1]).groupby(ym[::-1]).cumsum()[::-1]
    s |= (rank_from_end == 1).values

    return s


def _clean(obj):
    """Recursively replace non-finite floats (NaN/inf) with None for valid JSON."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def _ttest(in_group: np.ndarray, out_group: np.ndarray) -> dict:
    """Welch two-sample t-test of in-group vs out-group means."""
    t, p = stats.ttest_ind(in_group, out_group, equal_var=False)
    return {
        "n_in": int(len(in_group)),
        "n_out": int(len(out_group)),
        "mean_in": float(np.mean(in_group)),
        "mean_out": float(np.mean(out_group)),
        "mean_diff": float(np.mean(in_group) - np.mean(out_group)),
        "t_stat": float(t),
        "p_value": float(p),
    }


# ---------------------------------------------------------------------------
# Effect measurements
# ---------------------------------------------------------------------------

def day_of_week_effect(ret: pd.Series) -> dict:
    """Mean return for each weekday (Mon..Fri), each tested vs all other days."""
    out = {}
    names = {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday"}
    dow = ret.index.dayofweek
    for code, name in names.items():
        mask = dow == code
        if mask.sum() == 0:
            continue
        out[name] = _ttest(ret[mask].values, ret[~mask].values)
    return out


def month_of_year_effect(ret: pd.Series) -> dict:
    """Per-month means (vs rest) + January effect + Sell-in-May composite."""
    out = {}
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    mon = ret.index.month
    per_month = {}
    for m in range(1, 13):
        mask = mon == m
        if mask.sum() == 0:
            continue
        per_month[month_names[m - 1]] = _ttest(ret[mask].values, ret[~mask].values)
    out["per_month"] = per_month

    # "January effect": January vs all other months.
    jan = mon == 1
    out["january_effect"] = _ttest(ret[jan].values, ret[~jan].values)

    # "Sell in May and go away": weak half = May-Oct, strong half = Nov-Apr.
    # IN-group = the weak (May-Oct) half so a NEGATIVE mean_diff supports the saying.
    summer = (mon >= 5) & (mon <= 10)
    out["sell_in_may"] = _ttest(ret[summer].values, ret[~summer].values)
    out["sell_in_may"]["note"] = (
        "IN = May-Oct (weak half), OUT = Nov-Apr (strong half); a NEGATIVE "
        "mean_diff is consistent with the 'sell in May' saying."
    )
    return out


def turn_of_month_effect(ret: pd.Series) -> dict:
    """Turn-of-month window (last day + first 3 of next) vs all other days."""
    tom = _tom_membership(ret.index)
    return _ttest(ret[tom.values].values, ret[~tom.values].values)


def fomc_effect(ret: pd.Series) -> dict:
    """Scheduled-FOMC effects vs all other days.

    Two windows, both restricted to 2000-2023 where FOMC dates are defined:
      - announcement day  : the statement-release day itself.
      - pre-FOMC day      : the trading day immediately BEFORE it (the
                            Lucca-Moench 'pre-FOMC announcement drift').
    """
    fomc = pd.to_datetime(FOMC_DATES)
    # Restrict the whole comparison to the FOMC-covered span (2000-01-01 .. end).
    span = ret.index >= "2000-01-01"
    ret_span = ret[span]
    idx = ret_span.index

    ann_mask = idx.isin(fomc)

    # Pre-FOMC = the trading day immediately before an announcement day, found by
    # shifting announcement membership forward one trading bar.
    ann_series = pd.Series(ann_mask, index=idx)
    pre_mask = ann_series.shift(-1, fill_value=False).values  # day before announce

    out = {
        "n_fomc_dates_total": int(len(fomc)),
        "n_fomc_dates_matched": int(ann_mask.sum()),
        "span_start": str(idx[0].date()),
        "span_end": str(idx[-1].date()),
        "announcement_day": _ttest(ret_span[ann_mask].values, ret_span[~ann_mask].values),
        "pre_fomc_day": _ttest(ret_span[pre_mask].values, ret_span[~pre_mask].values),
    }
    return out


# ---------------------------------------------------------------------------
# Turn-of-month LONG/FLAT strategy
# ---------------------------------------------------------------------------

def _buyhold_strategy(spy: pd.DataFrame):
    """Plain long/flat buy&hold target (fixed share count, ~95% of capital)."""
    close = spy["Close"]
    first_price = float(close.iloc[0])
    full_position = max(1, int(INITIAL_CAPITAL * CAPITAL_FRACTION / first_price))
    target = pd.Series(full_position, index=close.index, dtype=int)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy


def _tom_strategy(spy: pd.DataFrame):
    """Long the full position on turn-of-month days, flat (cash) otherwise."""
    close = spy["Close"]
    first_price = float(close.iloc[0])
    full_position = max(1, int(INITIAL_CAPITAL * CAPITAL_FRACTION / first_price))
    tom = _tom_membership(close.index)
    target = (tom.astype(int) * full_position).astype(int)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        return int(target.loc[date]) if date in target.index else 0

    return strategy


def _run_backtest(spy: pd.DataFrame, strategy_func) -> dict:
    eng = BacktestEngine(INITIAL_CAPITAL, COMMISSION, SLIPPAGE)
    eng.run(spy, strategy_func, warmup_periods=WARMUP)
    m = eng.calculate_metrics()
    return {
        "total_return": m["total_return"],
        "annualised_return": m["annualised_return"],
        "sharpe_ratio": m["sharpe_ratio"],
        "max_drawdown": m["max_drawdown"],
        "calmar_ratio": m["calmar_ratio"],
        "win_rate": m["win_rate"],
        "num_trades": m["num_trades"],
        "final_equity": m["final_equity"],
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run():
    spy = load("SPY").sort_index()          # 2024+ stripped by data_loader
    ret = _daily_returns(spy)

    effects = {
        "day_of_week": day_of_week_effect(ret),
        "month_of_year": month_of_year_effect(ret),
        "turn_of_month": turn_of_month_effect(ret),
        "fomc": fomc_effect(ret),
    }

    strategy = {
        "turn_of_month": _run_backtest(spy, _tom_strategy(spy)),
        "spy_buy_hold": _run_backtest(spy, _buyhold_strategy(spy)),
    }

    out = {
        "module": "module_32_calendar",
        "method": (
            "Calendar/seasonality effects on SPY daily close-to-close returns "
            "(1993-2023, hold-out stripped). Each effect: in-group vs out-group "
            "mean return with a Welch two-sample t-test (scipy.stats.ttest_ind, "
            "equal_var=False). Effects: day-of-week, month-of-year (+ January "
            "effect + sell-in-May), turn-of-month (last trading day + first 3 of "
            "next), and scheduled-FOMC announcement & pre-FOMC drift (2000-2023). "
            "A long/flat turn-of-month strategy is then backtested via "
            "BacktestEngine(100000, 0.001, 0.0005), warmup 30, vs SPY buy&hold "
            "on the same engine/window."
        ),
        "params": {
            "initial_capital": INITIAL_CAPITAL,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "warmup": WARMUP,
            "capital_fraction": CAPITAL_FRACTION,
            "tom_lead_days": TOM_LEAD_DAYS,
            "ttest": "scipy.stats.ttest_ind (Welch, equal_var=False), two-sided",
        },
        "data_span": {
            "start": str(spy.index[0].date()),
            "end": str(spy.index[-1].date()),
            "n_trading_days": int(len(spy)),
            "n_return_days": int(len(ret)),
        },
        "effects": effects,
        "strategy_vs_buyhold": strategy,
        "caveats": (
            "Calendar anomalies are among the most data-mined results in finance. "
            "Many were discovered in-sample and decayed or vanished out-of-sample "
            "after publication (Sullivan-Timmermann-White 2001; McLean-Pontiff 2016). "
            "P-values here are UNADJUSTED for the many effects examined "
            "(5 weekdays + 12 months + composites + 2 FOMC windows + TOM), so the "
            "smallest p-values overstate significance. In-sample significance is a "
            "weak prior, not evidence of a tradeable edge; the turn-of-month "
            "strategy is also flat ~80% of the time, so it carries far less market "
            "risk than buy&hold and should be judged on Sharpe/Calmar, not total return."
        ),
    }

    os.makedirs(os.path.dirname(_RESULTS), exist_ok=True)
    with open(_RESULTS, "w") as f:
        # Emit standards-compliant JSON: NaN/inf (e.g. buy&hold win_rate with
        # only one trade) become null rather than a bare NaN literal.
        json.dump(_clean(out), f, indent=2)

    return out


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
