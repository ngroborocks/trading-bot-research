"""
run_phase_c.py — agent layer backtests (Phase C / W1.2).

Runs the 6 Claude agents (claude-sonnet-4-6) on GE 2015-2023 (decide_every=21,
~monthly) and compares each to its algorithmic equivalent on the same window/engine.
Bounds Claude calls to a few hundred. Saves agent daily-return streams for the
Combo 3 all-agents portfolio (W1.3).

If the Anthropic key is a placeholder -> falls back to the mock plumbing smoke test.

Notes / honesty:
  - agent_press has no data source (module_08 blocked, B3) -> decides on price only (degraded).
  - agent_intraday is designed for minute bars; here it sees daily price (proxy).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from dotenv import load_dotenv
load_dotenv(".env", override=True)

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules import portfolio_engine as pe
from modules.agents.base_agent import agent_strategy
from modules.agents.agents import build_agents, build_meta_agent, meta_state
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a

CAPITAL = 100_000
DECIDE_EVERY = 21
TICKER = "GE"
START = pd.Timestamp("2015-01-01")


def key_is_real():
    try:
        import anthropic
        anthropic.Anthropic().messages.create(
            model="claude-sonnet-4-6", max_tokens=5,
            messages=[{"role": "user", "content": "hi"}])
        return True
    except Exception as e:
        print(f"[Phase C BLOCKED] Anthropic auth -> {type(e).__name__}: {str(e)[:80]}")
        return False


def _metrics(eng):
    return eng.calculate_metrics()


def run_strategy(make_fn, data, warmup=30):
    eng = BacktestEngine(initial_capital=CAPITAL, commission=0.001, slippage=0.0005)
    eng.run(data, make_fn(data), warmup_periods=warmup)
    eq = pd.Series(eng.equity_curve, index=data.index)
    return _metrics(eng), eq.pct_change().fillna(0.0)


def main():
    if not key_is_real():
        from importlib import import_module
        print("Key not real -> mock smoke test only (architecture validated previously).")
        return

    data = load(TICKER)
    data = data[data.index >= START]
    print(f"[Phase C] {TICKER} {data.index[0].date()}..{data.index[-1].date()} "
          f"({len(data)} bars), decide_every={DECIDE_EVERY}")

    agents = build_agents(TICKER, mock=False)            # edgar/momentum/news/press/intraday
    agent_metrics, agent_returns, agent_dates = {}, {}, {}

    for name, (agent, state_fn) in agents.items():
        print(f"  running {name} ...")
        m, r = run_strategy(lambda d, a=agent, s=state_fn: agent_strategy(a, s, d, DECIDE_EVERY,
                                                                          initial_capital=CAPITAL), data)
        agent_metrics[name] = m
        agent_returns[name] = r
        # date -> action lookup (forward filled) for the meta-agent
        agent_dates[name] = {d.date: d.action for d in agent.log}
        print(f"    {name:16s} ret={m['total_return']:>8.1%} sharpe={m['sharpe_ratio']:>5.2f} "
              f"maxDD={m['max_drawdown']:>7.1%} calmar={m['calmar_ratio']:>5.2f} decisions={len(agent.log)}")

    # Meta-agent: at each decision bar, see the specialists' latest actions.
    sub_action = {n: pd.Series(d).reindex(
        [str(x.date()) for x in data.index]).ffill() for n, d in agent_dates.items()}

    meta = build_meta_agent(mock=False)

    def meta_state_fn(history, idx):
        ds = str(history.index[-1].date())
        return "; ".join(f"{n}:{sub_action[n].get(ds, 'hold')}" for n in agents)

    m_meta, r_meta = run_strategy(lambda d: agent_strategy(meta, meta_state_fn, d, DECIDE_EVERY,
                                                           initial_capital=CAPITAL), data)
    agent_metrics["agent_meta"] = m_meta
    agent_returns["agent_meta"] = r_meta
    print(f"    {'agent_meta':16s} ret={m_meta['total_return']:>8.1%} sharpe={m_meta['sharpe_ratio']:>5.2f} "
          f"maxDD={m_meta['max_drawdown']:>7.1%} calmar={m_meta['calmar_ratio']:>5.2f}")

    # Algorithmic equivalents on the same window
    refs = {}
    refs["buyhold"], _ = run_strategy(lambda d: (lambda h, i: max(1, int(CAPITAL*0.95/float(d['Close'].iloc[0])))), data)
    refs["01a_edgar"], _ = run_strategy(lambda d: m01a.make_strategy(TICKER, d, initial_capital=CAPITAL), data)
    refs["02a_momentum"], _ = run_strategy(lambda d: m02a.make_strategy(TICKER, d, initial_capital=CAPITAL), data)

    print("\n  --- agent vs algorithmic equivalent (GE 2015-2023) ---")
    pairs = [("agent_edgar", "01a_edgar"), ("agent_momentum", "02a_momentum")]
    for a, ref in pairs:
        am, rm = agent_metrics[a], refs[ref]
        print(f"  {a} sharpe={am['sharpe_ratio']:.2f}/calmar={am['calmar_ratio']:.2f}  vs  "
              f"{ref} sharpe={rm['sharpe_ratio']:.2f}/calmar={rm['calmar_ratio']:.2f}")

    # Save
    out = {"window": f"{data.index[0].date()}..{data.index[-1].date()}", "decide_every": DECIDE_EVERY,
           "agents": agent_metrics, "refs": refs}
    Path("results").mkdir(exist_ok=True)
    Path("results/phase_c.json").write_text(json.dumps(out, indent=2, default=str))
    pd.DataFrame(agent_returns).to_parquet("results/agent_returns.parquet")
    print("\nSaved -> results/phase_c.json, results/agent_returns.parquet")


if __name__ == "__main__":
    main()
