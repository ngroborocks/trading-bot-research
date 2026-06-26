"""
visualization.py — shared plotting utilities + chart generators (Session 10, W2).

Every chart is generated from the SAME backtests/results used in the paper (no
re-parameterization). Model-based strategies (01c, 03, 09) read their cached
score parquets, so no GPU/torch is needed. Charts save under charts/.

Run one set:   python modules/visualization.py equity|drawdowns|rolling|comparison|sub_periods|intuition
Run all:       python modules/visualization.py all
"""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules import portfolio_engine as pe
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_01c_edgar_ml as m01c
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_02b_meanrev as m02b
from modules.strategies.long_term import module_02c_adx as m02c
from modules.strategies.long_term import module_04_tfidf as m04
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.long_term import module_09_expanded_news as m09
from modules.news_loader import _load_cache

CHARTS = Path("charts")
CAP = 100_000
plt.rcParams.update({"figure.figsize": (11, 6), "axes.grid": True, "grid.alpha": 0.3,
                     "font.size": 10, "axes.titlesize": 13, "axes.titleweight": "bold",
                     "savefig.dpi": 130, "savefig.bbox": "tight"})


def _save(fig, rel):
    p = CHARTS / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p)
    plt.close(fig)
    print(f"  saved {p}")
    return str(p)


def _buyhold(data):
    sh = max(1, int(CAP * 0.95 / float(data["Close"].iloc[0])))
    return lambda h, i: sh


def _equity(make_fn, ticker, warmup, allow_holdout=False):
    data = load(ticker, include_holdout=allow_holdout)
    eng = BacktestEngine(initial_capital=CAP, commission=0.001, slippage=0.0005)
    eng.run(data, make_fn(data), warmup_periods=warmup, allow_holdout=allow_holdout)
    return pd.Series(eng.equity_curve, index=data.index)


# (factory, warmup) per strategy name, per ticker availability
def _strat_specs(ticker):
    specs = {
        "buy&hold":        (_buyhold, 1),
        "01a keyword":     (lambda d: m01a.make_strategy(ticker, d, initial_capital=CAP), 30),
        "01c-i FinBERT":   (lambda d: m01c.make_strategy(ticker, d, scorer="finbert", initial_capital=CAP), 30),
        "01c-ii DistilBERT": (lambda d: m01c.make_strategy(ticker, d, scorer="distilbert", initial_capital=CAP), 30),
        "01c-iii Claude":  (lambda d: m01c.make_strategy(ticker, d, scorer="claude", initial_capital=CAP), 30),
        "04 TF-IDF":       (lambda d: m04.make_strategy(ticker, d, initial_capital=CAP), 30),
        "02a momentum":    (lambda d: m02a.make_strategy(ticker, d, initial_capital=CAP), 252),
        "02b mean-rev":    (lambda d: m02b.make_strategy(ticker, d, initial_capital=CAP), 20),
        "02c ADX":         (lambda d: m02c.make_strategy(ticker, d, initial_capital=CAP), 28),
    }
    if ticker == "AAPL":
        specs["03 news (3src)"] = (lambda d: m03.make_strategy(ticker, d, sources=("edgar", "gdelt", "nyt"), initial_capital=CAP), 30)
        specs["09 news (4src)"] = (lambda d: m09.make_strategy(ticker, d, initial_capital=CAP), 30)
    if ticker == "SPY":  # SPY files no 8-Ks: only price strategies
        specs = {k: v for k, v in specs.items() if k in ("buy&hold", "02a momentum", "02b mean-rev", "02c ADX")}
    return specs


def _all_equities(ticker, allow_holdout=False):
    out = {}
    for name, (fac, wu) in _strat_specs(ticker).items():
        try:
            out[name] = _equity(fac, ticker, wu, allow_holdout)
        except Exception as e:
            print(f"  [skip {ticker}/{name}] {type(e).__name__}: {e}")
    return out


def _combo1():
    """Combo 1 equal-weight (02a SPY + 01a GE) portfolio + its components, aligned."""
    r_spy, _ = pe.sleeve_returns(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAP), "SPY", warmup=252)
    r_ge, _ = pe.sleeve_returns(lambda d: m01a.make_strategy("GE", d, initial_capital=CAP), "GE", warmup=30)
    res = pe.run_portfolio({"02a_SPY": r_spy, "01a_GE": r_ge}, pe.allocator_equal)
    return res["equity"], res["sleeve_equity"]["02a_SPY"], res["sleeve_equity"]["01a_GE"]


# ---------------------------------------------------------------------------
# W2.1 equity curves
# ---------------------------------------------------------------------------
def gen_equity():
    for tk in ["AAPL", "GE"]:
        eq = _equity(lambda d: m01a.make_strategy(tk, d, initial_capital=CAP), tk, 30)
        fig, ax = plt.subplots()
        ax.plot(eq.index, eq.values, color="steelblue", lw=1.3)
        ax.set_yscale("log"); ax.set_ylabel("Portfolio value ($, log)")
        ax.set_title(f"module_01a keyword EDGAR — {tk}")
        _save(fig, f"equity_curves/01a_keyword_edgar_{tk}.png")
    for tk in ["AAPL", "GE", "SPY"]:
        eq = _equity(lambda d: m02a.make_strategy(tk, d, initial_capital=CAP), tk, 252)
        fig, ax = plt.subplots()
        ax.plot(eq.index, eq.values, color="darkgreen", lw=1.3)
        ax.set_yscale("log"); ax.set_ylabel("Portfolio value ($, log)")
        ax.set_title(f"module_02a 12-1 momentum — {tk}")
        _save(fig, f"equity_curves/02a_momentum_{tk}.png")
    for tk in ["AAPL", "GE", "SPY"]:
        eqs = _all_equities(tk)
        fig, ax = plt.subplots(figsize=(12, 7))
        for name, eq in eqs.items():
            ax.plot(eq.index, eq.values, lw=1.0, label=name, alpha=0.85)
        ax.set_yscale("log"); ax.set_ylabel("Portfolio value ($, log)")
        ax.set_title(f"All strategies — {tk} (in-sample)")
        ax.legend(fontsize=7, ncol=2, loc="upper left")
        _save(fig, f"equity_curves/all_strategies_{tk}.png")
    # combo1 vs components
    combo, spy, ge = _combo1()
    fig, ax = plt.subplots()
    ax.plot(combo.index, combo.values, color="black", lw=1.8, label="Combo 1 (equal-weight)")
    ax.plot(spy.index, spy.values, color="darkgreen", lw=1.0, alpha=0.7, label="02a momentum (SPY)")
    ax.plot(ge.index, ge.values, color="steelblue", lw=1.0, alpha=0.7, label="01a EDGAR (GE)")
    ax.set_yscale("log"); ax.set_ylabel("Portfolio value ($, log)")
    ax.set_title("Combo 1 equal-weight vs components"); ax.legend(fontsize=9)
    _save(fig, "equity_curves/combo1_vs_components.png")


# ---------------------------------------------------------------------------
# W2.2 drawdowns
# ---------------------------------------------------------------------------
def _dd(eq):
    return (eq - eq.cummax()) / eq.cummax()


def gen_drawdowns():
    ge_bh = _equity(_buyhold, "GE", 1)
    ge_01a = _equity(lambda d: m01a.make_strategy("GE", d, initial_capital=CAP), "GE", 30)
    fig, ax = plt.subplots()
    ax.fill_between(_dd(ge_bh).index, _dd(ge_bh).values * 100, 0, color="red", alpha=0.3, label="buy & hold (−85.5%)")
    ax.fill_between(_dd(ge_01a).index, _dd(ge_01a).values * 100, 0, color="steelblue", alpha=0.5, label="01a EDGAR (−57.1%)")
    ax.set_ylabel("Drawdown (%)"); ax.set_title("GE drawdown: 01a EDGAR cuts −85.5% → −57.1%"); ax.legend()
    _save(fig, "drawdowns/01a_GE_full_period.png")
    # GFC window
    w0, w1 = pd.Timestamp("2007-10-01"), pd.Timestamp("2009-06-30")
    bh_w = ge_bh[(ge_bh.index >= w0) & (ge_bh.index <= w1)]
    a_w = ge_01a[(ge_01a.index >= w0) & (ge_01a.index <= w1)]
    fig, ax = plt.subplots()
    ax.fill_between(_dd(bh_w).index, _dd(bh_w).values * 100, 0, color="red", alpha=0.3, label="buy & hold (−82.7%)")
    ax.fill_between(_dd(a_w).index, _dd(a_w).values * 100, 0, color="steelblue", alpha=0.5, label="01a EDGAR (−27.4%)")
    ax.set_ylabel("Drawdown (%)"); ax.set_title("GE during the 2008 GFC — Finding 19b (−82.7% → −27.4%)"); ax.legend()
    _save(fig, "drawdowns/01a_GE_GFC.png")
    # all strategies underwater (GE)
    eqs = _all_equities("GE")
    fig, ax = plt.subplots(figsize=(12, 7))
    for name, eq in eqs.items():
        ax.plot(eq.index, _dd(eq).values * 100, lw=0.9, label=name, alpha=0.8)
    ax.set_ylabel("Drawdown (%)"); ax.set_title("Underwater plot — all GE strategies"); ax.legend(fontsize=7, ncol=2)
    _save(fig, "drawdowns/all_strategies_underwater.png")


# ---------------------------------------------------------------------------
# W2.3 rolling metrics
# ---------------------------------------------------------------------------
def _rolling_sharpe(eq, win=252, rf=0.04):
    r = eq.pct_change()
    excess = r - rf / 252
    return (excess.rolling(win).mean() / excess.rolling(win).std()) * np.sqrt(252)


def gen_rolling():
    combo, _, _ = _combo1()
    series = {
        "01a EDGAR (GE)": _equity(lambda d: m01a.make_strategy("GE", d, initial_capital=CAP), "GE", 30),
        "02a momentum (SPY)": _equity(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAP), "SPY", 252),
        "buy & hold (SPY)": _equity(_buyhold, "SPY", 1),
        "Combo 1 (equal)": combo,
    }
    fig, ax = plt.subplots()
    for name, eq in series.items():
        ax.plot(eq.index, _rolling_sharpe(eq).values, lw=1.1, label=name, alpha=0.85)
    ax.axhline(0, color="grey", lw=0.8); ax.set_ylabel("Rolling 252-day Sharpe")
    ax.set_title("Does the edge persist? Rolling 252-day Sharpe"); ax.legend(fontsize=8)
    _save(fig, "rolling/sharpe_252d_per_strategy.png")
    fig, ax = plt.subplots()
    for name, eq in series.items():
        ax.plot(eq.index, _dd(eq).values * 100, lw=1.0, label=name, alpha=0.85)
    ax.set_ylabel("Drawdown (%)"); ax.set_title("Drawdown over time per strategy"); ax.legend(fontsize=8)
    _save(fig, "rolling/drawdown_per_strategy.png")


# ---------------------------------------------------------------------------
# W2.4 comparison bars (from results JSONs — no backtests)
# ---------------------------------------------------------------------------
def _j(name):
    return json.loads(Path(f"results/{name}.json").read_text())


def gen_comparison():
    # in-sample vs OOS (Calmar)
    pe_ = _j("phase_e")
    names = ["02a_SPY_momentum", "01a_GE_edgar", "01a_AAPL_edgar", "combo1_equal", "buyhold_SPY", "buyhold_GE"]
    isv = [pe_[n]["in_sample"]["calmar_ratio"] for n in names]
    oosv = [pe_[n]["out_of_sample"]["calmar_ratio"] for n in names]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.bar(x - 0.2, isv, 0.4, label="in-sample", color="steelblue")
    ax.bar(x + 0.2, oosv, 0.4, label="out-of-sample (2024-26 bull)", color="orange")
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Calmar ratio"); ax.set_title("In-sample vs out-of-sample (Finding 19)"); ax.legend()
    _save(fig, "comparison/in_sample_vs_oos.png")
    # text methods converge on GE drawdown
    mc = _j("module_01c")["GE"]
    tf = _j("module_04")["GE"]["04"]
    methods = {"01a keyword": mc["01a"], "04 TF-IDF": tf, "01c-i FinBERT": mc["01c-i"],
               "01c-ii DistilBERT": mc["01c-ii"], "01c-iii Claude": mc["01c-iii"], "buy & hold": mc["buyhold"]}
    labels = list(methods); dd = [methods[k]["max_drawdown"] * 100 for k in labels]
    fig, ax = plt.subplots()
    colors = ["steelblue"] * (len(labels) - 1) + ["red"]
    ax.bar(labels, dd, color=colors)
    ax.set_ylabel("Max drawdown (%)"); ax.set_title("GE max drawdown: 5 text methods converge to −57.1% vs B&H −85.5%")
    ax.tick_params(axis="x", rotation=25)
    _save(fig, "comparison/by_method_GE.png")
    # allocators combo1
    pd_ = _j("phase_d")["combo1_momentum+edgar"]
    allocs = ["equal", "risk_parity", "kelly"]; cal = [pd_[a]["calmar_ratio"] for a in allocs]
    fig, ax = plt.subplots()
    ax.bar(allocs, cal, color=["green", "grey", "grey"])
    ax.set_ylabel("Calmar ratio"); ax.set_title("Combo 1 allocators: 1/N beats risk-parity & Kelly")
    _save(fig, "comparison/allocators_combo1.png")
    # agent vs algorithmic
    pc = _j("phase_c")
    pairs = [("agent_edgar", "01a_edgar"), ("agent_momentum", "02a_momentum")]
    fig, ax = plt.subplots()
    x = np.arange(len(pairs))
    ag = [pc["agents"][a]["sharpe_ratio"] for a, _ in pairs]
    al = [pc["refs"][r]["sharpe_ratio"] for _, r in pairs]
    ax.bar(x - 0.2, ag, 0.4, label="LLM agent", color="purple")
    ax.bar(x + 0.2, al, 0.4, label="algorithmic", color="grey")
    ax.set_xticks(x); ax.set_xticklabels([p[0] for p in pairs])
    ax.axhline(0, color="black", lw=0.8); ax.set_ylabel("Sharpe (GE 2015-23)")
    ax.set_title("Agents vs algorithmic equivalents (all Sharpe ≤ 0)"); ax.legend()
    _save(fig, "comparison/agent_vs_algorithmic.png")


# ---------------------------------------------------------------------------
# W2.5 sub-period analysis
# ---------------------------------------------------------------------------
def gen_sub_periods():
    windows = {"dotcom_2000_2002": ("2000-01-01", "2002-12-31"),
               "gfc_2008_2009": ("2007-10-01", "2009-06-30"),
               "covid_march_2020": ("2020-02-01", "2020-06-30")}
    ge_bh = _equity(_buyhold, "GE", 1)
    ge_01a = _equity(lambda d: m01a.make_strategy("GE", d, initial_capital=CAP), "GE", 30)
    spy_bh = _equity(_buyhold, "SPY", 1)
    spy_02a = _equity(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAP), "SPY", 252)
    for key, (s, e) in windows.items():
        s, e = pd.Timestamp(s), pd.Timestamp(e)
        fig, ax = plt.subplots()
        for eq, lab, c in [(ge_bh, "GE buy&hold", "lightcoral"), (ge_01a, "GE 01a EDGAR", "steelblue"),
                           (spy_bh, "SPY buy&hold", "lightgreen"), (spy_02a, "SPY 02a momentum", "darkgreen")]:
            w = eq[(eq.index >= s) & (eq.index <= e)]
            if len(w):
                ax.plot(w.index, (w / w.iloc[0] * 100).values, lw=1.3, label=lab, color=c)
        ax.axhline(100, color="grey", lw=0.7)
        ax.set_ylabel("Value (start = 100)"); ax.set_title(f"Bear sub-period: {key.replace('_', ' ')}"); ax.legend(fontsize=8)
        _save(fig, f"sub_periods/{key}.png")


# ---------------------------------------------------------------------------
# W2.6 frequency-spike intuition
# ---------------------------------------------------------------------------
def gen_intuition():
    price = load("GE")["Close"]
    filings = _load_cache("edgar", "GE").copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    # trailing 90-day filing count on the price calendar
    counts = []
    for d in price.index:
        counts.append(((filings["published_at"] < d) & (filings["published_at"] >= d - pd.Timedelta(days=90))).sum())
    counts = pd.Series(counts, index=price.index)
    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax1.plot(price.index, price.values, color="black", lw=1.0, label="GE price")
    ax1.set_yscale("log"); ax1.set_ylabel("GE price ($, log)")
    ax2 = ax1.twinx()
    ax2.fill_between(counts.index, counts.values, 0, color="red", alpha=0.3)
    ax2.set_ylabel("8-K filings in trailing 90 days", color="red")
    ax1.set_title("The actual edge: GE price vs EDGAR 8-K filing density (spikes precede distress)")
    _save(fig, "intuition/edgar_filing_frequency_overlay.png")


GENERATORS = {"equity": gen_equity, "drawdowns": gen_drawdowns, "rolling": gen_rolling,
              "comparison": gen_comparison, "sub_periods": gen_sub_periods, "intuition": gen_intuition}


if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    targets = GENERATORS if which == "all" else {which: GENERATORS[which]}
    for name, fn in targets.items():
        print(f"== generating {name} ==")
        fn()
    print("done.")
