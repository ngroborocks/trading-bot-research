"""
module_43_narrative_signal.py (Finding 60) — Narrative-Aware Signal.

IDEA
----
Combine whatever per-platform narrative reads are available (Reddit / StockTwits
/ YouTube / Twitter, each produced by modules/live/narrative_core) into a single
Claude "meta-thesis" call, which returns a BUY / SELL / HOLD decision with
reasoning. Two variants:

  - "trend"      : trade WITH the crowd — BUY when the synthesized narrative is
                   bullish with conviction, SELL when bearish with conviction.
  - "contrarian" : FADE extremes — SELL into euphoria, BUY into capitulation.

FORWARD-ONLY STATUS (cannot be backtested)
------------------------------------------
There is NO free historical social data (Reddit's Pushshift archive is dead;
StockTwits/Twitter history is paid/unavailable; YouTube "top" is survivorship-
biased). Every input is a real-time read, so this strategy can only run forward
on live narratives. It cannot be run through the BacktestEngine — there is no
as-of-date crowd series to replay. This module is a SCAFFOLD: it consumes cached
narrative reads if present, else raises a clear blocker.

ANTI-FABRICATION
----------------
decide() reads cached narrative JSON written by the collectors. If none exist,
it raises — it does not invent narratives or a signal. The meta-thesis is itself
a Claude call over REAL cached reads only.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

NARRATIVE_DIR = Path("data/social/narrative")
MODEL = "claude-sonnet-4-6"
PLATFORMS = ["reddit", "stocktwits", "youtube", "twitter"]

_META_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["BUY", "SELL", "HOLD"]},
        "confidence": {"type": "number", "description": "0..1 confidence in the action."},
        "reasoning": {"type": "string", "description": "Why, citing the platform narratives."},
    },
    "required": ["action", "confidence", "reasoning"],
    "additionalProperties": False,
}


def _load_cached_narratives(ticker: str, date: str) -> dict:
    """Load whatever per-platform narrative reads exist for (ticker, date).

    Collectors all write data/social/narrative/{ticker}_{date}.json via the
    shared core (one file per ticker/date), tagging _platform. To keep multiple
    platforms distinct we also accept per-platform files named
    {ticker}_{date}_{platform}.json if a caller chose to write them. Returns
    {platform: narrative_dict}."""
    found: dict[str, dict] = {}
    base = NARRATIVE_DIR / f"{ticker}_{date}.json"
    if base.exists():
        d = json.loads(base.read_text(encoding="utf-8"))
        found[d.get("_platform", "unknown")] = d
    for plat in PLATFORMS:
        p = NARRATIVE_DIR / f"{ticker}_{date}_{plat}.json"
        if p.exists():
            found[plat] = json.loads(p.read_text(encoding="utf-8"))
    return found


def decide(ticker: str, date: str, variant: str = "trend") -> dict:
    """Synthesize available platform narratives into BUY/SELL/HOLD + reasoning.

    SCAFFOLD: requires at least one cached narrative read for (ticker, date).
    Raises a blocker if none exist (no fabrication, no backtest possible)."""
    if variant not in ("trend", "contrarian"):
        raise ValueError("variant must be 'trend' or 'contrarian'")

    narratives = _load_cached_narratives(ticker, date)
    if not narratives:
        raise FileNotFoundError(
            f"BLOCKED-ON-HISTORY/DATA: no cached narrative reads for {ticker} on {date} "
            f"in {NARRATIVE_DIR}. This strategy is FORWARD-ONLY — there is no free "
            f"historical social data to backtest on. Run a collector first "
            f"(reddit_narrative / stocktwits_narrative / youtube_narrative), which writes "
            f"data/social/narrative/{ticker}_{date}.json, then call decide() again.")

    load_dotenv(".env", override=True)
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY missing from .env for the meta-thesis call.")

    stance = (
        "Trade WITH the crowd: BUY when the synthesized narrative is bullish with real "
        "conviction; SELL when bearish with conviction; otherwise HOLD."
        if variant == "trend" else
        "Trade AGAINST extremes (contrarian fade): SELL into broad euphoria (crowded "
        "blow-off top), BUY into broad capitulation (despair / give-up). When there is no "
        "extreme, HOLD."
    )
    summary = "\n".join(
        f"- {plat}: narrative={n.get('dominant_narrative')!r} sentiment={n.get('sentiment')} "
        f"conviction={n.get('conviction')} euphoria={n.get('euphoria_flag')} "
        f"capitulation={n.get('capitulation_flag')} claims={n.get('notable_claims')}"
        for plat, n in narratives.items()
    )

    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=(
            "You are a portfolio manager forming a single thesis from retail-crowd "
            "narrative reads across platforms. Decide BUY / SELL / HOLD for the given "
            f"variant. {stance} Base your call ONLY on the supplied narrative reads; do "
            "not invent data. If platforms disagree or signals are weak, prefer HOLD."),
        thinking={"type": "adaptive"},
        output_config={"format": {"type": "json_schema", "schema": _META_SCHEMA}},
        messages=[{"role": "user", "content":
                   f"Ticker {ticker}, date {date}, variant '{variant}'.\n"
                   f"Available platform narratives:\n{summary}"}],
    )
    text = next(b.text for b in response.content if b.type == "text")
    result = json.loads(text)
    result.update({"_ticker": ticker, "_date": date, "_variant": variant,
                   "_platforms": list(narratives.keys()), "_model": MODEL})
    return result


def make_strategy(ticker, data, variant="trend", **kw):
    """BacktestEngine-shaped factory — provided for interface parity ONLY.

    There is no free historical social data, so this CANNOT be backtested. Calling
    the returned strategy raises, by design, to prevent silently producing a
    fabricated signal inside a backtest loop."""
    def strategy(history, idx):
        raise NotImplementedError(
            "module_43 is FORWARD-ONLY and cannot be backtested: no free historical "
            "social-narrative series exists. Use decide(ticker, date, variant) live "
            "against cached real-time narrative reads instead.")
    return strategy


if __name__ == "__main__":
    import sys
    from datetime import datetime, timezone
    tk = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    dt = sys.argv[2] if len(sys.argv) > 2 else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    var = sys.argv[3] if len(sys.argv) > 3 else "trend"
    try:
        print(json.dumps(decide(tk, dt, var), indent=2))
    except (FileNotFoundError, RuntimeError) as e:
        print(f"BLOCKED:\n{e}")
