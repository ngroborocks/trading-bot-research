"""
tiered.py — route sentiment work to the cheapest capable tier (W3).

  tier="bulk"      -> local open-weight model (free, on the cuda:1 4070 Ti) for
                      high-volume per-document scoring.
  tier="reasoning" -> Claude (claude-sonnet-4-6) for synthesis / final trade decisions.

Configurable per call. `cross_validate()` runs BOTH and flags low-confidence when they
disagree on direction (W3.1). This is an ADDED, opt-in layer — it does not change the
existing Claude/Gemini code paths; callers opt in by importing it.

DEFAULT_LOCAL_MODEL is the W2 benchmark winner; override per call or via the
LOCAL_SENTIMENT_MODEL env var. The local tier talks to the cuda:1-pinned Ollama server
(OLLAMA_HOST, default :11435).
"""
import os

from modules.llm.local_client import LocalSentimentClient
from modules.llm.claude_client import ClaudeSentimentClient

# Set from the Session-16 benchmark (results/llm_sentiment_benchmark.json). Bulk default is
# hermes3:8b — qwen3:8b won the valid-JSON/agreement selection but is a reasoning model
# (~18 s/doc), ~15-18x too slow for bulk; hermes3:8b is the agreed throughput pick (fallback
# gemma2:9b). All scorers are ~chance on the weak label (F80), so this is a speed/reliability
# choice with no predictive-edge cost. Override per call or via LOCAL_SENTIMENT_MODEL.
DEFAULT_LOCAL_MODEL = os.getenv("LOCAL_SENTIMENT_MODEL", "hermes3:8b")
DEFAULT_CLAUDE_MODEL = "claude-sonnet-4-6"
DEFAULT_OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11435")

_clients = {}


def _local(model=None):
    model = model or DEFAULT_LOCAL_MODEL
    key = ("local", model, DEFAULT_OLLAMA_HOST)
    if key not in _clients:
        _clients[key] = LocalSentimentClient(model, host=DEFAULT_OLLAMA_HOST)
    return _clients[key]


def _claude(model=None):
    model = model or DEFAULT_CLAUDE_MODEL
    key = ("claude", model)
    if key not in _clients:
        _clients[key] = ClaudeSentimentClient(model)
    return _clients[key]


def score(text, tier="bulk", ticker="", kind="Text", model=None):
    """Score one document. tier='bulk' -> local (free); tier='reasoning' -> Claude."""
    if tier == "reasoning":
        return _claude(model).score(text, ticker, kind)
    return _local(model).score(text, ticker, kind)


def bulk_score(texts, ticker="", kind="Text", model=None):
    """Score many documents on the local (free) tier — the default for bulk grunt work."""
    c = _local(model)
    return [c.score(t, ticker, kind) for t in texts]


def cross_validate(text, ticker="", kind="Text", local_model=None, claude_model=None):
    """Score with both tiers; flag low-confidence when they disagree on direction.

    Returns {local, claude, agree, low_confidence, sentiment} where `sentiment` is the
    Claude value on disagreement (trust the reasoning tier) else the two-tier average.
    """
    lo = _local(local_model).score(text, ticker, kind)
    cl = _claude(claude_model).score(text, ticker, kind)
    same_dir = (lo["sentiment"] >= 0) == (cl["sentiment"] >= 0)
    return {
        "local": lo, "claude": cl, "agree": bool(same_dir),
        "low_confidence": not bool(same_dir),
        "sentiment": cl["sentiment"] if not same_dir else round((lo["sentiment"] + cl["sentiment"]) / 2, 4),
    }
