"""
stocktwits_narrative.py — attempt the KEYLESS public StockTwits endpoint for a
current snapshot, then run any returned messages through the narrative core.

STATUS: ATTEMPT KEYLESS-LIVE (current snapshot only; NO history)
---------------------------------------------------------------
StockTwits has a public, key-less symbol-stream endpoint:

    https://api.stocktwits.com/api/2/streams/symbol/{TICKER}.json

When it works, it returns roughly the latest ~30 messages for a symbol — a
CURRENT snapshot, never a back-history (full history is a PAID product). It is
also rate-limited and, in practice, frequently returns 403 / 429 to
unauthenticated callers from cloud/datacenter IPs. So treat this as best-effort:
if it returns messages, we score them as a real live demo and save it; if it
blocks, we record the verbatim HTTP status/body and move on. No fabrication
either way.

ANTI-FABRICATION
----------------
If the endpoint blocks or returns zero messages, this raises with the verbatim
server response. It never substitutes invented messages.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

from modules.live.narrative_core import analyze_narrative

ENDPOINT = "https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
SNAPSHOT_DIR = Path("data/social/snapshots")
# A browser-ish UA; the endpoint is keyless but picky about clients.
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
    "Accept": "application/json",
}


def fetch_snapshot(ticker: str, timeout: int = 15) -> dict:
    """Hit the keyless StockTwits symbol stream. Returns the parsed JSON on HTTP
    200; otherwise raises RuntimeError carrying the VERBATIM status + body so the
    block can be documented (no fabrication)."""
    url = ENDPOINT.format(ticker=ticker.upper())
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
    except requests.RequestException as e:
        raise RuntimeError(f"BLOCKED-NETWORK: request to {url} failed: {e!r}") from e

    if resp.status_code != 200:
        body = resp.text[:1000]
        raise RuntimeError(
            f"BLOCKED-ON-ENDPOINT: StockTwits keyless endpoint returned "
            f"HTTP {resp.status_code} for {ticker}. Verbatim body:\n{body}")
    try:
        return resp.json()
    except ValueError as e:
        raise RuntimeError(
            f"BLOCKED-ON-ENDPOINT: StockTwits returned non-JSON for {ticker}: "
            f"{resp.text[:500]!r}") from e


def _messages_to_texts(payload: dict) -> list[str]:
    msgs = payload.get("messages", []) or []
    texts = []
    for m in msgs:
        body = (m.get("body") or "").strip()
        if not body:
            continue
        # StockTwits attaches an explicit Bullish/Bearish label when the user set one.
        sentiment = (m.get("entities", {}) or {}).get("sentiment") or {}
        tag = f"[{sentiment.get('basic')}] " if sentiment.get("basic") else ""
        texts.append(f"(stocktwits) {tag}{body}")
    return texts


def collect_stocktwits_narrative(ticker: str = "AAPL", date: str | None = None,
                                 save: bool = True) -> dict:
    """ATTEMPT a live StockTwits snapshot for one ticker and score it.

    On success: scores the real messages, saves the raw snapshot to
    data/social/snapshots/{ticker}_{date}.json, and returns the narrative read.
    On block: raises RuntimeError with the verbatim server response."""
    payload = fetch_snapshot(ticker)
    texts = _messages_to_texts(payload)
    if not texts:
        raise RuntimeError(
            f"StockTwits returned 0 usable messages for {ticker} — nothing real to "
            f"score, and this module does not fabricate messages.")

    date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if save:
        SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        raw_path = SNAPSHOT_DIR / f"{ticker}_{date}.json"
        raw_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    result = analyze_narrative(ticker, texts, date=date)
    result["_platform"] = "stocktwits"
    result["_snapshot_messages"] = len(texts)
    return result


if __name__ == "__main__":
    import sys
    tk = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    try:
        print(json.dumps(collect_stocktwits_narrative(tk), indent=2))
    except RuntimeError as e:
        print(f"BLOCKED:\n{e}")
