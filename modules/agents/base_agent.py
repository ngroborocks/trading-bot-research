"""
base_agent.py — Claude-driven trading agent abstraction (Phase C).

An Agent takes a market_state (the data it is allowed to see at a point in time)
and returns (action, confidence, reasoning) using claude-sonnet-4-6 with
chain-of-thought prompting and prompt caching on its (static) system prompt.

STATUS: ready-to-run, results BLOCKED on a real ANTHROPIC_API_KEY (the key in
.env is a placeholder -> 401). Use mock=True to smoke-test the agent->backtest
plumbing without Claude (mock returns HOLD; it is NOT a result).

Backtest adapter: `agent_strategy()` turns an Agent into a BacktestEngine
strategy. To bound cost, the agent only DECIDES every `decide_every` bars
(default 21 ≈ monthly on daily data) and holds its last action between decisions
— a daily-bar Claude call per bar over 30 years would be ~7,500 calls/agent.
Every decision is logged (timestamp, action, confidence, reasoning, data seen).
"""

import json
import os
from dataclasses import dataclass, field

MODEL = "claude-sonnet-4-6"


@dataclass
class Decision:
    date: str
    action: str        # "buy" | "sell" | "hold"
    confidence: float  # 0..1
    reasoning: str


@dataclass
class Agent:
    name: str
    system_prompt: str
    mock: bool = False
    _client: object = field(default=None, repr=False)
    log: list = field(default_factory=list)

    def _client_lazy(self):
        if self._client is None:
            from dotenv import load_dotenv
            load_dotenv(".env")
            import anthropic
            self._client = anthropic.Anthropic()
        return self._client

    def decide(self, date: str, market_state: str) -> Decision:
        if self.mock:
            d = Decision(date, "hold", 0.0, "mock mode (no Claude call)")
            self.log.append(d)
            return d
        client = self._client_lazy()
        msg = client.messages.create(
            model=MODEL,
            max_tokens=400,
            system=[{"type": "text", "text": self.system_prompt,
                     "cache_control": {"type": "ephemeral"}}],   # cache the static role
            messages=[{"role": "user", "content": (
                f"Date: {date}\nData you can see:\n{market_state}\n\n"
                "Think step by step, then output ONLY a JSON object: "
                '{"action":"buy|sell|hold","confidence":0..1,"reasoning":"<=15 words"}')}],
        )
        raw = msg.content[0].text
        try:
            obj = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
            d = Decision(date, str(obj["action"]).lower(),
                         float(obj.get("confidence", 0.5)), str(obj.get("reasoning", ""))[:200])
        except Exception as e:
            d = Decision(date, "hold", 0.0, f"parse error: {e}")
        self.log.append(d)
        return d


def agent_strategy(agent: Agent, state_fn, data, decide_every: int = 21,
                   initial_capital: float = 100_000.0, capital_fraction: float = 0.95):
    """Adapt an Agent into a BacktestEngine strategy.

    state_fn(history, idx) -> str : the market_state text the agent may see at bar idx
    (must use only data through idx — no look-ahead). The agent re-decides every
    `decide_every` bars; "buy"->full position, "sell"->flat, "hold"->keep prior.
    """
    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    state = {"pos": 0}

    def strategy(history, idx):
        if idx % decide_every == 0:
            d = agent.decide(str(history.index[-1].date()), state_fn(history, idx))
            if d.action == "buy":
                state["pos"] = full_position
            elif d.action == "sell":
                state["pos"] = 0
            # "hold" keeps prior
        return state["pos"]

    return strategy
