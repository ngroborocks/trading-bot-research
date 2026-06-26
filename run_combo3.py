"""
run_combo3.py — Combo 3: all-agents portfolio (W1.3).

Loads the agent daily-return streams saved by run_phase_c.py and combines the 5
specialist agents (excluding the meta-agent, which is itself a combiner) under the
three allocators. Updates results/phase_d.json's combo3 entry.
"""

import json
from pathlib import Path

import pandas as pd

from modules import portfolio_engine as pe

SPECIALISTS = ["agent_edgar", "agent_momentum", "agent_news", "agent_press", "agent_intraday"]


def main():
    rets = pd.read_parquet("results/agent_returns.parquet")
    sleeves = {c: rets[c] for c in SPECIALISTS if c in rets.columns}
    print(f"Combo 3 sleeves: {list(sleeves)} over {len(rets)} days")

    out = {}
    for alloc_name, alloc in pe.ALLOCATORS.items():
        res = pe.run_portfolio(sleeves, alloc)
        m = res["metrics"]
        out[alloc_name] = {**m, "start": res["start"], "end": res["end"], "n_days": res["n_days"]}
        print(f"  [{alloc_name:11s}] ret={m['total_return']:>8.1%} sharpe={m['sharpe_ratio']:>5.2f} "
              f"maxDD={m['max_drawdown']:>7.1%} calmar={m['calmar_ratio']:>5.2f}  ({res['start']}..{res['end']})")

    # also report meta-agent standalone for context
    if "agent_meta" in rets.columns:
        mm = pe.metrics_from_returns(rets["agent_meta"])
        out["_meta_standalone"] = mm
        print(f"  [meta solo  ] ret={mm['total_return']:>8.1%} sharpe={mm['sharpe_ratio']:>5.2f} "
              f"maxDD={mm['max_drawdown']:>7.1%} calmar={mm['calmar_ratio']:>5.2f}")

    pd_path = Path("results/phase_d.json")
    data = json.loads(pd_path.read_text()) if pd_path.exists() else {}
    data["combo3_all_agents"] = out
    pd_path.write_text(json.dumps(data, indent=2, default=str))
    print(f"\nUpdated -> {pd_path} (combo3_all_agents)")


if __name__ == "__main__":
    main()
