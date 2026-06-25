"""
run_phase_c.py — agent layer (Phase C).

If a real ANTHROPIC_API_KEY is present: backtest each specialist agent vs its
algorithmic equivalent, plus the meta-agent, on GE (daily). Otherwise: report the
blocker and run a MOCK smoke test proving the agent->BacktestEngine plumbing works
(mock agents return HOLD; NOT a result).

To bound Claude cost, agents decide every ~21 bars (monthly) — see base_agent.
"""

import os

from dotenv import load_dotenv
load_dotenv(".env")

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.agents.base_agent import agent_strategy
from modules.agents.agents import build_agents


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


def smoke_test():
    print("\n=== MOCK smoke test (agent->backtest plumbing; NOT a result) ===")
    data = load("GE")
    agents = build_agents("GE", mock=True)
    agent, state_fn = agents["agent_momentum"]
    eng = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
    eng.run(data, agent_strategy(agent, state_fn, data, decide_every=21), warmup_periods=252)
    print(f"plumbing OK - agent made {len(agent.log)} mock decisions; "
          f"trades={eng.calculate_metrics()['num_trades']} (mock=HOLD -> flat, expected).")


def main():
    if key_is_real():
        print("Real Anthropic key detected — run full agent vs algo backtests here.")
        # (left to execute once unblocked: loop agents, agent_strategy(...), compare to
        #  module_01a/02a/09/08/05, then meta-agent over sub-decisions.)
    else:
        print("Skipping real agent backtests (Finding 17). Building/validating architecture only.")
        smoke_test()


if __name__ == "__main__":
    main()
