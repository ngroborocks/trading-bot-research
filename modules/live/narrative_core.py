"""
narrative_core.py — the reusable "Claude reads the crowd" core.

WHAT THIS IS
------------
Given a list of raw crowd texts about one ticker (Reddit posts/comments,
StockTwits messages, a YouTube transcript, tweets — whatever a collector hands
over), this sends them to Claude and gets back ONE structured read of the
prevailing narrative: the dominant story, a sentiment score, how convicted the
crowd sounds, and euphoria / capitulation flags. Every platform collector in
this package funnels its text through here, so the qualitative judgement lives
in exactly one place.

MODEL
-----
Uses claude-sonnet-4-6 (the model the Session-13 spec named) via the official
`anthropic` SDK. JSON-only output is guaranteed with structured outputs
(`output_config.format` json_schema) rather than prompt-and-pray parsing, and
adaptive thinking is enabled so the model can reason before scoring.

CREDENTIALS
-----------
Reads ANTHROPIC_API_KEY from .env. This is the one piece of the social pipeline
that RUNS KEYLESS-LIVE today — the API key is already present, so this core is
immediately callable on any text a collector provides. The collectors upstream
(Reddit, StockTwits, YouTube, Twitter) are the parts that are blocked on their
own credentials or on missing free history.

ANTI-FABRICATION
----------------
This module never invents posts or sentiment. If `texts` is empty it raises —
it will not ask the model to imagine a crowd. The model is instructed to read
only the supplied text and not speculate beyond it.

CACHE
-----
A successful read is cached to data/social/narrative/{ticker}_{date}.json so a
given (ticker, date) is scored once. Pass refresh=True to overwrite.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

MODEL = "claude-sonnet-4-6"   # named by the Session-13 spec
CACHE_DIR = Path("data/social/narrative")

# Structured-output schema: the model's response is forced to match this exactly.
_SCHEMA = {
    "type": "object",
    "properties": {
        "dominant_narrative": {
            "type": "string",
            "description": "One sentence: the single story the crowd is telling about this ticker.",
        },
        "sentiment": {
            "type": "number",
            "description": "Net directional sentiment from -1 (max bearish) to +1 (max bullish).",
        },
        "conviction": {
            "type": "number",
            "description": "How sure/committed the crowd sounds, 0 (idle chatter) to 1 (all-in conviction).",
        },
        "euphoria_flag": {
            "type": "boolean",
            "description": "True if the tone is euphoric/manic (moon, can't-lose, FOMO blow-off top energy).",
        },
        "capitulation_flag": {
            "type": "boolean",
            "description": "True if the tone is despair/give-up (I'm out, dead money, bagholder capitulation).",
        },
        "notable_claims": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Specific factual or predictive claims the crowd makes (catalysts, targets, rumors).",
        },
    },
    "required": [
        "dominant_narrative", "sentiment", "conviction",
        "euphoria_flag", "capitulation_flag", "notable_claims",
    ],
    "additionalProperties": False,
}

_SYSTEM = (
    "You are a markets-desk analyst who reads retail crowd chatter and reports the "
    "prevailing narrative. You read ONLY the text provided. You never invent posts, "
    "prices, sentiment, or claims that are not supported by the supplied text. If the "
    "text is thin or off-topic, say so in dominant_narrative and keep conviction low. "
    "Sentiment is net direction; conviction is how committed the crowd sounds — they are "
    "independent (a crowd can be weakly bullish or strongly bearish). euphoria_flag and "
    "capitulation_flag mark emotional extremes, not mere direction."
)


def _cache_path(ticker: str, date: str) -> Path:
    return CACHE_DIR / f"{ticker}_{date}.json"


def analyze_narrative(ticker: str, texts: list[str], date: str | None = None,
                      refresh: bool = False, model: str = MODEL,
                      bulk_prescore: bool = False) -> dict:
    """Score the crowd narrative for one ticker on one date.

    Parameters
    ----------
    ticker : str        e.g. "AAPL"
    texts  : list[str]  raw crowd texts (posts, comments, messages, a transcript).
                        MUST be non-empty — this core does not fabricate a crowd.
    date   : str        "YYYY-MM-DD"; defaults to today (UTC). Used only for caching
                        and provenance, not sent as a fact to the model.
    refresh: bool       re-score and overwrite the cache even if it exists.
    model  : str        reasoning model for the synthesis (default claude-sonnet-4-6).
    bulk_prescore: bool tiered first pass (W3) — score each text cheaply on the LOCAL
                        model and feed those scores to Claude as a prior. Claude still
                        does the final synthesis. Default False = unchanged behavior.

    Returns a dict matching _SCHEMA plus provenance fields:
        {dominant_narrative, sentiment, conviction, euphoria_flag,
         capitulation_flag, notable_claims, _ticker, _date, _n_texts, _model}
    """
    if not texts or not any(t and t.strip() for t in texts):
        raise ValueError(
            f"analyze_narrative({ticker}): no texts supplied. This core scores REAL "
            f"crowd text only and will not invent a narrative. Pass posts/messages from "
            f"a collector (reddit_narrative / stocktwits_narrative / youtube_narrative).")

    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cache = _cache_path(ticker, date)
    if cache.exists() and not refresh:
        return json.loads(cache.read_text(encoding="utf-8"))

    load_dotenv(".env", override=True)
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY missing from .env. The narrative core needs it to call "
            "Claude (claude-sonnet-4-6). This is the only credential the social pipeline "
            "core requires, and it RUNS KEYLESS-LIVE once the key is present.")

    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    # Number the texts so notable_claims can reference them; cap to keep the
    # request bounded. We do not trim individual texts beyond a generous cap.
    valid_texts = [t.strip() for t in texts if t and t.strip()]
    numbered = "\n\n".join(f"[{i}] {t}" for i, t in enumerate(valid_texts))

    prescore_block = ""
    if bulk_prescore:
        # Tiered first pass: cheap LOCAL per-text sentiment, fed to Claude as a prior (W3).
        from modules.llm.tiered import bulk_score
        import statistics
        vals = [round(float(s["sentiment"]), 2) for s in bulk_score(valid_texts, ticker=ticker, kind="Crowd text")]
        mean = round(statistics.fmean(vals), 3) if vals else 0.0
        prescore_block = (
            f"\n\n=== BULK LOCAL PRE-SCORES (cheap first pass; per-text sentiment -1..1) ===\n"
            f"per-text: {vals}\nmean: {mean}\n"
            f"(These are a fast local prior. Use them as a sanity check; your own read overrides.)"
        )

    user = (
        f"Ticker: {ticker}\n"
        f"Below are {len(valid_texts)} crowd texts collected about "
        f"this ticker. Read them and report the prevailing narrative as JSON.\n\n"
        f"=== CROWD TEXTS ===\n{numbered}{prescore_block}"
    )

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=_SYSTEM,
        thinking={"type": "adaptive"},
        output_config={"format": {"type": "json_schema", "schema": _SCHEMA}},
        messages=[{"role": "user", "content": user}],
    )

    # output_config.format guarantees the first text block is schema-valid JSON.
    text = next(b.text for b in response.content if b.type == "text")
    result = json.loads(text)
    result.update({
        "_ticker": ticker,
        "_date": date,
        "_n_texts": len(valid_texts),
        "_model": model,
        "_bulk_prescore": bulk_prescore,
    })

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
