"""
claude_client.py — Claude sentiment scoring via forced tool-use (W1.2).

Identical .score() contract to LocalSentimentClient. Forced tool-use guarantees
schema-valid structured output across anthropic SDK versions (more robust than the
output_config json_schema path, which S13 flagged as unverified here). Serves as the
quality/cost reference in the benchmark and as the reasoning tier in production.
"""
import os
import time

from dotenv import load_dotenv

from modules.llm import SENTIMENT_SCHEMA, SYSTEM, build_user, coerce

MODEL = "claude-sonnet-4-6"
# List price, USD per 1M tokens. Set from authoritative pricing (modules/llm/README.md).
PRICING = {
    "claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
    "claude-opus-4-8": {"input": 5.0, "output": 25.0},
    "claude-haiku-4-5": {"input": 1.0, "output": 5.0},
}

_TOOL = {
    "name": "record_sentiment",
    "description": "Record the forward-looking sentiment assessment for the stock.",
    "input_schema": SENTIMENT_SCHEMA,
}


class ClaudeSentimentClient:
    def __init__(self, model=MODEL, api_key=None, max_tokens=512):
        load_dotenv(".env", override=True)
        self.model = model
        self.max_tokens = max_tokens
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY missing from .env (needed for the Claude tier).")
        import anthropic
        self.client = anthropic.Anthropic(api_key=key)

    def score(self, text, ticker="", kind="Text"):
        t0 = time.time()
        resp = self.client.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=SYSTEM,
            tools=[_TOOL], tool_choice={"type": "tool", "name": "record_sentiment"},
            messages=[{"role": "user", "content": build_user(text, ticker, kind)}],
        )
        latency = time.time() - t0
        valid = True
        try:
            raw = next(b.input for b in resp.content if b.type == "tool_use")
        except StopIteration:
            valid, raw = False, {}
        out = coerce(raw)
        it, ot = resp.usage.input_tokens, resp.usage.output_tokens
        p = PRICING.get(self.model, {"input": 0.0, "output": 0.0})
        out.update({
            "_model": self.model, "_valid_json": valid, "_latency_s": round(latency, 3),
            "_input_tokens": it, "_output_tokens": ot,
            "_tokens_per_s": round(ot / latency, 1) if latency else None,
            "_cost_usd": round(it / 1e6 * p["input"] + ot / 1e6 * p["output"], 6),
        })
        return out


def score_sentiment(text, model=MODEL, ticker="", kind="Text"):
    return ClaudeSentimentClient(model).score(text, ticker, kind)
