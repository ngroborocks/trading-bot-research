"""
explain.py — plain-English explanation of today's signal, via claude-sonnet-4-6.

Computes the same signal as signal_today, then asks Claude to explain it in a few
plain sentences for a non-expert.

    python -m modules.runtime.explain --ticker GE --strategy 01a
    python -m modules.runtime.explain --portfolio combo1

Requires ANTHROPIC_API_KEY in .env. Advisory/research only — not financial advice.
"""

import argparse
import os

from dotenv import load_dotenv

from modules.live.live_runner import COMBO
from modules.runtime.signal_today import _one

SYSTEM = (
    "You explain a single day's algorithmic paper-trading signal in plain English for a "
    "non-expert. Use 3-4 short sentences. State the action clearly, then explain the reason "
    "in everyday language, then note the confidence. Be accurate to the data given; do not "
    "invent numbers; no hype; this is a research/paper-trading signal, not financial advice."
)


def _explain(sig):
    load_dotenv(".env", override=True)
    import anthropic
    client = anthropic.Anthropic()
    facts = (f"Ticker {sig['ticker']}, strategy {sig['strategy']}, signal as-of {sig['signal_date']}. "
             f"Action: {sig['action']} (state {sig['state']}). Confidence {sig['confidence']:.0%} (heuristic). "
             f"Suggested position: ${sig['suggested_value']:,.0f}. Model reasoning: {sig['reasoning']}.")
    msg = client.messages.create(
        model="claude-sonnet-4-6", max_tokens=250,
        system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": facts}])
    return msg.content[0].text.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker")
    ap.add_argument("--strategy", choices=["01a", "02a"])
    ap.add_argument("--portfolio", choices=["combo1"])
    a = ap.parse_args()

    if a.portfolio == "combo1":
        sigs = [_one(t, s, w) for t, s, w in COMBO]
    elif a.ticker and a.strategy:
        sigs = [_one(a.ticker.upper(), a.strategy)]
    else:
        ap.error("provide --ticker T --strategy {01a,02a}  OR  --portfolio combo1")

    for sig in sigs:
        print(f"\n--- {sig['ticker']} [{sig['strategy']}] ---")
        print(_explain(sig))


if __name__ == "__main__":
    main()
