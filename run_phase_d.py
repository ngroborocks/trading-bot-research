"""
run_phase_d.py — portfolio combinations x allocation methods (Phase D).

Each combo combines standalone strategy "sleeves" (run through the locked
BacktestEngine -> daily return streams) under three allocators (equal / risk
parity / Kelly), all look-ahead-free. Builds the portfolio-level master table.

Combos:
  1  02a momentum (SPY) + 01a EDGAR (GE)              [instrument-routed, the core thesis]
  2  + 08 press releases (GE)                          [added once module_08 exists]
  4  best long-term + best day-trading                 [cross-frequency; daily-resampled]
  3  all agents                                         [BLOCKED on Anthropic key]

Saves results/phase_d.json.
"""

import json
from pathlib import Path

import pandas as pd

from modules import portfolio_engine as pe
from modules.backtest_engine import BacktestEngine
from modules.intraday_loader import load_intraday_rth
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.intraday import module_06_intraday_news as m06

CAPITAL = 100_000


def sleeve(make, ticker, warmup):
    ret, _ = pe.sleeve_returns(make, ticker, warmup=warmup)
    return ret


def intraday_daily_sleeve(make, ticker, warmup=30):
    """Daily-resampled return stream from an intraday strategy (for cross-frequency combos)."""
    data = load_intraday_rth(ticker)
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, make(data), warmup_periods=warmup)
    eq = pd.Series(eng.equity_curve, index=data.index)
    daily_eq = eq.resample("1D").last().dropna()
    daily_eq.index = daily_eq.index.normalize()
    return daily_eq.pct_change().fillna(0.0)


def run_combo(name, sleeves):
    print(f"\n=== {name} ===")
    out = {}
    # standalone references
    for sname, ret in sleeves.items():
        m = pe.metrics_from_returns(ret.loc[ret.index >= ret.index[0]])
        print(f"  [standalone] {sname:14s} ret={m['total_return']:>8.1%} "
              f"sharpe={m['sharpe_ratio']:>5.2f} maxDD={m['max_drawdown']:>7.1%} calmar={m['calmar_ratio']:>5.2f}")
    for alloc_name, alloc in pe.ALLOCATORS.items():
        res = pe.run_portfolio(sleeves, alloc)
        m = res["metrics"]
        out[alloc_name] = {**m, "start": res["start"], "end": res["end"], "n_days": res["n_days"]}
        print(f"  [{alloc_name:11s}] ret={m['total_return']:>8.1%} sharpe={m['sharpe_ratio']:>5.2f} "
              f"maxDD={m['max_drawdown']:>7.1%} calmar={m['calmar_ratio']:>5.2f}  ({res['start']}..{res['end']})")
    return out


def main():
    results = {}

    # Combo 1: instrument-routed core thesis
    sleeves1 = {
        "02a_SPY_mom": sleeve(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAPITAL), "SPY", 252),
        "01a_GE_edgar": sleeve(lambda d: m01a.make_strategy("GE", d, initial_capital=CAPITAL), "GE", 30),
    }
    results["combo1_momentum+edgar"] = run_combo("Combo 1: 02a momentum (SPY) + 01a EDGAR (GE)", sleeves1)

    # Combo 2: + module_08 press releases (GE) -> BLOCKED (no PR data, Finding 14).
    # Without the press sleeve it degenerates to Combo 1; recorded as blocked.
    results["combo2_+press"] = {"blocked": "module_08 has no free PR data source (B3)"}
    print("\n=== Combo 2: + 08 press releases -> BLOCKED (no PR data, B3) ===")

    # Combo 4: best long-term (02a momentum SPY) + best day-trading (06 news overlay, AAPL intraday).
    # Cross-frequency: the intraday sleeve is daily-resampled. Overlap = 2020-2023.
    sleeves4 = {
        "02a_SPY_LT": sleeve(lambda d: m02a.make_strategy("SPY", d, initial_capital=CAPITAL), "SPY", 252),
        "06_AAPL_DT": intraday_daily_sleeve(lambda d: m06.make_strategy("AAPL", d, initial_capital=CAPITAL), "AAPL"),
    }
    results["combo4_bestLT+bestDT"] = run_combo("Combo 4: best LT (02a SPY) + best DT (06 AAPL intraday)", sleeves4)

    # Combo 3: all agents -> BLOCKED on Anthropic key (Finding 17).
    results["combo3_all_agents"] = {"blocked": "Phase C agents need real ANTHROPIC_API_KEY"}
    print("\n=== Combo 3: all agents -> BLOCKED (Anthropic key) ===")

    Path("results").mkdir(exist_ok=True)
    Path("results/phase_d.json").write_text(json.dumps(results, indent=2, default=str))
    print("\nSaved -> results/phase_d.json")


if __name__ == "__main__":
    main()
