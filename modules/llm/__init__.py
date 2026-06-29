"""
modules.llm — unified sentiment-scoring clients across backends.

One shared task contract (schema + system prompt + prompt builder) so a local
Ollama model, Claude, and (when its key lands) Gemini are drop-in swappable:

    from modules.llm.local_client import LocalSentimentClient
    from modules.llm.claude_client import ClaudeSentimentClient

    client = LocalSentimentClient("llama3.1:8b")     # or ClaudeSentimentClient()
    out = client.score("Apple warns of weak iPhone demand", ticker="AAPL", kind="Headline")
    # -> {sentiment: -0.6, confidence: 0.7, reasoning: "...",
    #     _model, _valid_json, _latency_s, _tokens_per_s, _input_tokens, _output_tokens, _cost_usd}

Every backend's .score() returns the SAME dict shape. The tiered helper
`score(text, tier=...)` (modules.llm.tiered) routes bulk work to a local model and
reasoning-heavy work to Claude — see modules/llm/README.md.
"""

# Shared structured-output schema (the unit of agreement across all backends).
SENTIMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "sentiment": {
            "type": "number",
            "description": "Forward-looking sentiment for the stock, -1 (very bearish) to +1 (very bullish); 0 neutral.",
        },
        "confidence": {
            "type": "number",
            "description": "How sure you are, 0 (guessing) to 1 (certain).",
        },
        "reasoning": {
            "type": "string",
            "description": "One short clause justifying the score.",
        },
    },
    "required": ["sentiment", "confidence", "reasoning"],
    "additionalProperties": False,
}

SYSTEM = (
    "You are a financial-sentiment analyst. Given a news headline or an excerpt from an "
    "SEC filing about a company, rate the FORWARD-LOOKING sentiment for that company's "
    "stock: will this text, on its own, read as bullish or bearish for the share price? "
    "sentiment is the net direction from -1 (very bearish) to +1 (very bullish), 0 neutral. "
    "confidence is how sure you are (0-1). reasoning is one short clause. Judge only the "
    "supplied text; do not invent facts."
)


def build_user(text: str, ticker: str = "", kind: str = "Text") -> str:
    tail = f"\n\nRate the forward sentiment for {ticker}." if ticker else "\n\nRate the forward sentiment."
    return f"{kind}: {text.strip()}{tail}"


def coerce(raw: dict) -> dict:
    """Clamp/validate a backend's raw fields into the contract (defensive — small models drift)."""
    def num(x, lo, hi, default):
        try:
            v = float(x)
        except (TypeError, ValueError):
            return default
        return max(lo, min(hi, v))
    return {
        "sentiment": num(raw.get("sentiment"), -1.0, 1.0, 0.0),
        "confidence": num(raw.get("confidence"), 0.0, 1.0, 0.0),
        "reasoning": str(raw.get("reasoning", ""))[:300],
    }
