"""
module_03_multisource_news.py — combined EDGAR + GDELT + NYT news sentiment.

Uses FinBERT (ProsusAI/finbert) as the sentiment model. Rationale: FinBERT was
pre-trained on financial *news*, which is exactly GDELT/NYT's domain — the same
reason it underperformed on SEC filings (Finding 08) should make it the right
tool here. The trained 01c models collapsed at n=136 and the 01a keyword lists
are 8-K-specific, so FinBERT zero-shot is the "winning" sentiment model for news.

Per-document score = P(positive) - P(negative)  in [-1, 1].

Signal: for each trading day, mean document sentiment over a trailing 30-day
window across the selected sources. Position logic matches the 01-series:
    composite < -0.1  -> flat (clear negative-news risk-off)
    else              -> fully invested.
NOTE: the EDGAR filing-frequency-spike detector is intentionally NOT used here —
a spike in news *volume* is not inherently bearish (product launches make news
too), unlike a spike in 8-K filings. module_03 is pure sentiment.

Text per source: EDGAR -> full_text; GDELT -> headline (no body cached);
NYT -> full_text if present else headline.

Only AAPL has GDELT/NYT caches, so this module is AAPL-only.

HARD RULE: FinBERT inference on the 4070 Ti (5090 masked via CUDA_VISIBLE_DEVICES=1).
"""

import os
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "1")   # 4070 Ti only

import numpy as np
import pandas as pd
from pathlib import Path

from modules.news_loader import _load_cache

SOURCES = ("edgar", "gdelt", "nyt")
_FINBERT = None


def _to_naive(s):
    """Normalize a timestamp series to tz-naive (GDELT/NYT are tz-aware, EDGAR isn't)."""
    return pd.to_datetime(s, utc=True).dt.tz_localize(None)


def _load_finbert():
    global _FINBERT
    if _FINBERT is None:
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        device = "cuda" if torch.cuda.is_available() else "cpu"
        tok = AutoTokenizer.from_pretrained("ProsusAI/finbert")
        model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert").to(device).eval()
        id2label = {int(k): v.lower() for k, v in model.config.id2label.items()}
        pos_i = next(i for i, n in id2label.items() if n == "positive")
        neg_i = next(i for i, n in id2label.items() if n == "negative")
        _FINBERT = (tok, model, device, pos_i, neg_i)
    return _FINBERT


def _finbert_scores(texts):
    """Batch FinBERT. Returns list of P(pos)-P(neg) in [-1,1], one per text."""
    import torch
    tok, model, device, pos_i, neg_i = _load_finbert()
    scores, BATCH = [], 32
    with torch.no_grad():
        for i in range(0, len(texts), BATCH):
            batch = [t if isinstance(t, str) and t else "neutral" for t in texts[i:i + BATCH]]
            enc = tok(batch, truncation=True, max_length=512, padding=True,
                      return_tensors="pt").to(device)
            probs = torch.softmax(model(**enc).logits, dim=-1).cpu().numpy()
            scores.extend((probs[:, pos_i] - probs[:, neg_i]).tolist())
    return scores


def _text_for(source: str, df: pd.DataFrame) -> list:
    """Pick the best available text column for each source."""
    full = df["full_text"].fillna("").astype(str)
    head = df["headline"].fillna("").astype(str) if "headline" in df.columns else pd.Series([""] * len(df))
    if source == "gdelt":
        return head.tolist()                                  # GDELT body not cached
    # edgar / nyt: prefer full_text, fall back to headline
    return [f if len(f) > 5 else h for f, h in zip(full, head)]


def _get_source_scores(ticker: str, source: str) -> pd.DataFrame:
    """Per-document FinBERT scores for one source. Cols: published_at, score. Cached."""
    cache = Path(f"data/news/{source}/{ticker}_finbert03.parquet")
    if cache.exists():
        out = pd.read_parquet(cache)
        out["published_at"] = _to_naive(out["published_at"])
        return out

    df = _load_cache(source, ticker)
    if df.empty:
        return pd.DataFrame(columns=["published_at", "score"])
    df = df.copy()
    df["published_at"] = _to_naive(df["published_at"])
    df = df.sort_values("published_at")
    print(f"[module_03] FinBERT scoring {len(df)} {source}/{ticker} docs...")
    df["score"] = _finbert_scores(_text_for(source, df))

    out = df[["published_at", "score"]].reset_index(drop=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cache, index=False)
    print(f"[module_03] cached -> {cache}")
    return out


def _build_signal_table(scores: pd.DataFrame, trading_index, lookback_days):
    if scores.empty:
        return pd.DataFrame({"sentiment": 0.0, "composite": 0.0}, index=trading_index)
    scores = scores.sort_values("published_at")
    sentiment = []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        mask = (scores["published_at"] < date) & (scores["published_at"] >= window_start)
        recent = scores[mask]
        sentiment.append(float(recent["score"].mean()) if not recent.empty else 0.0)
    sig = pd.DataFrame({"sentiment": sentiment}, index=trading_index)
    sig["composite"] = sig["sentiment"]
    return sig


def make_strategy(ticker, data, sources=SOURCES, lookback_days=30,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    """Combine FinBERT sentiment across `sources` into one risk-off signal.

    sources: any subset of ("edgar","gdelt","nyt").
    """
    frames = [_get_source_scores(ticker, s) for s in sources]
    frames = [f for f in frames if not f.empty]
    combined = (pd.concat(frames, ignore_index=True) if frames
                else pd.DataFrame(columns=["published_at", "score"]))
    combined["published_at"] = _to_naive(combined["published_at"])

    signals = _build_signal_table(combined, data.index, lookback_days)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
