"""
smoke_test.py (T10) — reproducibility smoke suite.

Re-runs 3 canonical IN-SAMPLE (pre-2024) backtests through the frozen BacktestEngine and asserts
the metrics still match the stored `results/*.json` within tolerance. This is the one-command
proof that the engine still reproduces published numbers.

  1. 02a 12-1 momentum on SPY        vs results/module_02.json["SPY"]["02a"]
  2. 01a EDGAR keyword sleeve on GE   vs results/champion_stack_insample.json["best_single_01a_GE"]
  3. champion stack v9 (in-sample)    vs results/champion_stack_insample.json["champion_stack_v9"]

IN-SAMPLE ONLY — the loaders enforce the 2024+ hold-out cutoff; this suite never touches it and
never edits stored results (it only reads them as the expected values).

Run from repo root:  venv\\Scripts\\python scripts/smoke_test.py
Exit 0 = all reproduce within tolerance, 1 = a mismatch (engine drift).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RATIO_TOL = 0.02      # abs tolerance for sharpe / max_drawdown / calmar
RET_REL_TOL = 0.05    # relative tolerance for total_return
RATIO_KEYS = ["sharpe_ratio", "max_drawdown", "calmar_ratio"]


def _cmp(name, got, exp):
    ok = True
    for k in RATIO_KEYS:
        d = abs(got[k] - exp[k])
        flag = "ok" if d <= RATIO_TOL else "MISMATCH"
        if d > RATIO_TOL:
            ok = False
        print(f"    {k:14s} got={got[k]:+.4f}  stored={exp[k]:+.4f}  |d|={d:.4f}  {flag}")
    if "total_return" in got and "total_return" in exp:
        rel = abs(got["total_return"] - exp["total_return"]) / max(abs(exp["total_return"]), 1e-9)
        flag = "ok" if rel <= RET_REL_TOL else "MISMATCH"
        if rel > RET_REL_TOL:
            ok = False
        print(f"    {'total_return':14s} got={got['total_return']:+.4f}  stored={exp['total_return']:+.4f}  rel={rel:.3f}  {flag}")
    print(f"  [{name}] -> {'PASS' if ok else 'FAIL'}")
    return ok


def test_02a_spy():
    from modules.backtest_engine import BacktestEngine
    from modules.data_loader import load
    from modules.strategies.long_term import module_02a_momentum as m02a
    data = load("SPY")
    strat = m02a.make_strategy("SPY", data, initial_capital=100_000)
    eng = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
    eng.run(data, strat, warmup_periods=252)
    got = eng.calculate_metrics()
    exp = json.loads(Path("results/module_02.json").read_text())["SPY"]["02a"]
    return _cmp("02a momentum / SPY", got, exp)


def test_01a_ge():
    from modules import portfolio_engine as pe
    from run_capital_manager import build_sleeves
    sleeves = build_sleeves(allow_holdout=False)
    got = pe.metrics_from_returns(sleeves["01a_GE"])
    exp = json.loads(Path("results/champion_stack_insample.json").read_text())["best_single_01a_GE"]
    return _cmp("01a EDGAR / GE", got, exp)


def test_champion_stack():
    from modules import portfolio_engine as pe
    from modules.agents.capital_manager_champions import champion_stack
    got = pe.metrics_from_returns(champion_stack(allow_holdout=False))
    exp = json.loads(Path("results/champion_stack_insample.json").read_text())["champion_stack_v9"]
    return _cmp("champion stack v9", got, exp)


def main():
    print("Reproducibility smoke suite (in-sample, frozen engine 100k/0.1%/0.05%):")
    results = []
    for fn in (test_02a_spy, test_01a_ge, test_champion_stack):
        try:
            results.append(fn())
        except Exception as e:
            import traceback
            print(f"  [{fn.__name__}] ERROR: {type(e).__name__}: {e}")
            traceback.print_exc()
            results.append(False)
    ok = all(results)
    print(f"\nRESULT: {'PASS - all 3 reproduce within tolerance' if ok else 'FAIL - see mismatches above'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
