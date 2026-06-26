"""
run_cost_sensitivity.py — Finding 22: cost-sensitivity sweep (W1.1).

Re-runs the headline strategies at 5 total-per-fill cost levels and asks:
does the "nothing beats buy & hold" / transaction-cost-wall conclusion survive
different cost assumptions?

Cost levels (total bps per fill): 0, 5, 10, 15 (= locked default), 20.
Each total is split commission:slippage in the current 2:1 ratio:
    commission = L * (2/3) / 10000
    slippage   = L * (1/3) / 10000
    L=15 -> commission=0.001, slippage=0.0005 (the locked default).

Strategies reuse EXISTING module code (no signal re-implementation):
  Daily (modules.data_loader.load):
    - buyhold (always long)
    - 01a keyword EDGAR        (GE, AAPL)
    - 02a momentum             (SPY, GE, AAPL)
    - 03-edgar FinBERT         (AAPL, sources=('edgar',))
    - combo1                   (02a-SPY + 01a-GE, equal-weight)
  Intraday cost-wall demo (modules.intraday_loader.load_intraday_rth +
  run_module_05.intraday_metrics for corrected annualization):
    - 05 intraday technicals   (AAPL)

For combo1 the swept cost is applied INSIDE each sleeve's BacktestEngine run
(sleeve_returns hardcodes 0.001/0.0005, so we call BacktestEngine directly per
sleeve at the swept cost and combine the two return streams equal-weight via
portfolio_engine.run_portfolio with the equal allocator).

Outputs:
  results/cost_sensitivity.json
  charts/cost_sensitivity/<strategy>.png
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from modules import portfolio_engine as pe
from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.intraday_loader import load_intraday_rth
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.intraday import module_05_intraday_tech as m05
from run_module_05 import intraday_metrics

CAPITAL = 100_000
COST_LEVELS_BPS = [0, 5, 10, 15, 20]
METRIC_KEYS = ("total_return", "sharpe_ratio", "max_drawdown", "calmar_ratio", "num_trades")


def split_cost(bps):
    """Split a total per-fill cost (bps) into (commission, slippage) at the 2:1 ratio."""
    commission = bps * (2.0 / 3.0) / 10_000.0
    slippage = bps * (1.0 / 3.0) / 10_000.0
    return commission, slippage


def _pick(metrics):
    """Keep only the recorded metric keys; NaN -> None so JSON is valid."""
    out = {}
    for k in METRIC_KEYS:
        v = metrics.get(k)
        if isinstance(v, float) and v != v:   # NaN
            v = None
        out[k] = v
    return out


# ---------------------------------------------------------------------------
# Per-strategy runners — each returns metrics dict for one cost level
# ---------------------------------------------------------------------------

def run_daily(make, ticker, warmup, data, bps):
    commission, slippage = split_cost(bps)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, make(ticker, data), warmup_periods=warmup)
    return _pick(eng.calculate_metrics())


def run_buyhold(ticker, warmup, data, bps):
    commission, slippage = split_cost(bps)
    shares = max(1, int(CAPITAL * 0.95 / float(data["Close"].iloc[0])))
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, lambda h, i: shares, warmup_periods=warmup)
    return _pick(eng.calculate_metrics())


def _sleeve_ret(make, ticker, warmup, bps):
    """One strategy's daily return stream at the swept cost (sleeve_returns hardcodes
    the default cost, so we run BacktestEngine directly here)."""
    commission, slippage = split_cost(bps)
    data = load(ticker)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, make(ticker, data), warmup_periods=warmup)
    eq = pd.Series(eng.equity_curve, index=data.index, name="equity")
    return eq.pct_change().fillna(0.0)


def run_combo1(bps):
    """02a momentum SPY + 01a EDGAR GE, equal-weight, cost applied inside each sleeve."""
    sleeves = {
        "02a_SPY_mom": _sleeve_ret(m02a.make_strategy, "SPY", 252, bps),
        "01a_GE_edgar": _sleeve_ret(m01a.make_strategy, "GE", 30, bps),
    }
    res = pe.run_portfolio(sleeves, pe.allocator_equal)
    m = dict(res["metrics"])
    # run_portfolio gives no trade count; report total trades across the two sleeves.
    m["num_trades"] = None
    return _pick(m)


def run_intraday05(ticker, bps):
    commission, slippage = split_cost(bps)
    data = load_intraday_rth(ticker)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=commission, slippage=slippage)
    eng.run(data, m05.make_strategy(ticker, data, initial_capital=CAPITAL), warmup_periods=30)
    base = eng.calculate_metrics()
    # corrected intraday annualization (engine assumes 252 daily bars)
    m = intraday_metrics(eng.equity_curve, base["num_trades"], base["win_rate"])
    return _pick(m)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def plot_strategy(strategy_label, per_cost, out_dir):
    """per_cost: {bps: metrics}. Plot Calmar and total_return vs cost level."""
    bps = sorted(per_cost.keys())
    calmar = [per_cost[b].get("calmar_ratio") for b in bps]
    total = [per_cost[b].get("total_return") for b in bps]

    fig, ax1 = plt.subplots(figsize=(8, 5))
    ax1.plot(bps, total, marker="o", color="steelblue", label="Total return")
    ax1.set_xlabel("Total cost per fill (bps)")
    ax1.set_ylabel("Total return", color="steelblue")
    ax1.tick_params(axis="y", labelcolor="steelblue")
    ax1.axhline(0, color="grey", linestyle="--", linewidth=0.8)
    ax1.axvline(15, color="black", linestyle=":", linewidth=0.8, label="locked default (15 bps)")

    ax2 = ax1.twinx()
    ax2.plot(bps, calmar, marker="s", color="darkred", label="Calmar")
    ax2.set_ylabel("Calmar ratio", color="darkred")
    ax2.tick_params(axis="y", labelcolor="darkred")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=8, loc="best")

    ax1.set_title(f"{strategy_label} — metric vs cost level")
    fig.tight_layout()
    path = out_dir / f"{strategy_label}.png"
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Main sweep
# ---------------------------------------------------------------------------

# (label, kind, args) — kind dispatches to the right runner.
DAILY_JOBS = [
    ("buyhold_GE",   "buyhold", ("GE", 1)),
    ("buyhold_AAPL", "buyhold", ("AAPL", 1)),
    ("buyhold_SPY",  "buyhold", ("SPY", 1)),
    ("01a_GE",       "daily",   (m01a.make_strategy, "GE", 30)),
    ("01a_AAPL",     "daily",   (m01a.make_strategy, "AAPL", 30)),
    ("02a_SPY",      "daily",   (m02a.make_strategy, "SPY", 252)),
    ("02a_GE",       "daily",   (m02a.make_strategy, "GE", 252)),
    ("02a_AAPL",     "daily",   (m02a.make_strategy, "AAPL", 252)),
    ("03edgar_AAPL", "daily",   (lambda t, d: m03.make_strategy(t, d, sources=("edgar",),
                                                                initial_capital=CAPITAL), "AAPL", 30)),
    ("combo1",       "combo1",  ()),
]


def main():
    charts_dir = Path("charts/cost_sensitivity")
    charts_dir.mkdir(parents=True, exist_ok=True)

    results = {"cost_levels_bps": COST_LEVELS_BPS, "cost_split": {}, "strategies": {}}
    for b in COST_LEVELS_BPS:
        c, s = split_cost(b)
        results["cost_split"][str(b)] = {"commission": round(c, 8), "slippage": round(s, 8)}

    # Cache daily data once per ticker (re-running engine is cheap; reloading is not).
    daily_data = {}

    def get_daily(ticker):
        if ticker not in daily_data:
            daily_data[ticker] = load(ticker)
        return daily_data[ticker]

    # ---- daily strategies ----
    for label, kind, args in DAILY_JOBS:
        results["strategies"][label] = {}
        print(f"\n=== {label} ({kind}) ===")
        for b in COST_LEVELS_BPS:
            try:
                if kind == "buyhold":
                    ticker, warmup = args
                    m = run_buyhold(ticker, warmup, get_daily(ticker), b)
                elif kind == "daily":
                    make, ticker, warmup = args
                    m = run_daily(make, ticker, warmup, get_daily(ticker), b)
                elif kind == "combo1":
                    m = run_combo1(b)
                else:
                    raise ValueError(f"unknown kind {kind}")
                results["strategies"][label][str(b)] = m
                print(f"  {b:>2d}bps  ret={fmt(m['total_return'])}  sharpe={fmt(m['sharpe_ratio'])}  "
                      f"maxDD={fmt(m['max_drawdown'])}  calmar={fmt(m['calmar_ratio'])}  "
                      f"trades={m['num_trades']}")
            except Exception as e:
                results["strategies"][label][str(b)] = {"error": f"{type(e).__name__}: {e}"}
                print(f"  {b:>2d}bps  ERROR -> {type(e).__name__}: {e}")

    # ---- intraday module_05 (the cost-wall demonstration) ----
    label = "05_intraday_AAPL"
    results["strategies"][label] = {}
    print(f"\n=== {label} (intraday cost-wall demo) ===")
    for b in COST_LEVELS_BPS:
        try:
            m = run_intraday05("AAPL", b)
            results["strategies"][label][str(b)] = m
            print(f"  {b:>2d}bps  ret={fmt(m['total_return'])}  sharpe={fmt(m['sharpe_ratio'])}  "
                  f"maxDD={fmt(m['max_drawdown'])}  calmar={fmt(m['calmar_ratio'])}  "
                  f"trades={m['num_trades']}")
        except Exception as e:
            results["strategies"][label][str(b)] = {"error": f"{type(e).__name__}: {e}"}
            print(f"  {b:>2d}bps  ERROR -> {type(e).__name__}: {e}")

    # ---- save json ----
    out = Path("results/cost_sensitivity.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"\nResults saved -> {out}")

    # ---- charts ----
    for label, per_cost_str in results["strategies"].items():
        per_cost = {int(b): m for b, m in per_cost_str.items() if "error" not in m}
        if len(per_cost) >= 2:
            p = plot_strategy(label, per_cost, charts_dir)
            print(f"chart -> {p}")
        else:
            print(f"chart skipped for {label} (insufficient successful runs)")


def fmt(v):
    return f"{v:>9.4f}" if isinstance(v, (int, float)) else f"{str(v):>9s}"


if __name__ == "__main__":
    main()
