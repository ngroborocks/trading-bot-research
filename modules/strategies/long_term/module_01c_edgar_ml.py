"""
module_01c_edgar_ml.py — EDGAR 8-K signal from a *trained* model (module_01c).

Same composite-signal framework as module_01a / module_01b (so the backtest is
apples-to-apples). Only the per-filing scoring function changes:

    01c-i   scorer="finbert"     fine-tuned ProsusAI/finbert  (models/finbert_01c_v2/final)
    01c-ii  scorer="distilbert"  distilbert-base-uncased head (models/distilbert_01c_v2/final)
    01c-iii scorer="claude"      claude-sonnet-4-6 reasoning  (Anthropic API)

Each scorer maps one filing's BODY text (modules/edgar_text.filing_body — from the first
Item heading onward; T26 fix for Finding 81, where every scorer saw only the SEC cover
page) to a sentiment-like score in [-1, 1]:
    ML models : score = P(bullish) - P(bearish)   (3-class softmax)
    Claude    : score = model's forward-return confidence, -1..+1

Composite = model_signal + freq_signal   (freq_signal = -1 on a filing-count
spike, identical to 01a/01b). Position logic identical:
    composite < -0.1 -> 0 shares (exit), else neutral_position (stay invested).

Scores are cached to data/news/edgar/{ticker}_01c_{scorer}_body.parquet (repo-anchored).
The pre-T26 caches {ticker}_01c_{scorer}.parquet (cover-page text, v1 models) are kept as
the F09 artifacts and are no longer read.

HARD RULE: ML inference runs on the 4070 Ti only. We mask the 5090 with
CUDA_VISIBLE_DEVICES=1 before torch is imported (see top of file).
"""

import os
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "1")   # 4070 Ti only; hide 5090

import numpy as np
import pandas as pd
from pathlib import Path

from modules.news_loader import _load_cache, _CACHE_DIR
from modules.edgar_text import filing_body

_ROOT = Path(__file__).resolve().parents[3]
MODEL_DIRS = {
    "finbert":    _ROOT / "models/finbert_01c_v2/final",
    "distilbert": _ROOT / "models/distilbert_01c_v2/final",
}
CLAUDE_MODEL = "claude-sonnet-4-6"


# ---------------------------------------------------------------------------
# Scorers: filing full_text -> score in [-1, 1]
# ---------------------------------------------------------------------------

def _score_transformer(filings: pd.DataFrame, model_dir: Path) -> pd.DataFrame:
    """Run a fine-tuned HF classifier on every filing. score = P(bull) - P(bear)."""
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification

    if not model_dir.exists():
        raise FileNotFoundError(
            f"Model not found at {model_dir}. Train it first "
            f"(python train_module_01c.py ...).")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(device).eval()
    # label index order from training: 0=bearish, 1=neutral, 2=bullish
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    bear_i = next(i for i, n in id2label.items() if n == "bearish")
    bull_i = next(i for i, n in id2label.items() if n == "bullish")

    texts = [filing_body(t) for t in filings["full_text"].fillna("").astype(str)]
    scores = []
    BATCH = 16
    with torch.no_grad():
        for i in range(0, len(texts), BATCH):
            batch = texts[i:i + BATCH]
            enc = tok(batch, truncation=True, max_length=512, padding=True,
                      return_tensors="pt").to(device)
            probs = torch.softmax(model(**enc).logits, dim=-1).cpu().numpy()
            scores.extend((probs[:, bull_i] - probs[:, bear_i]).tolist())

    out = filings[["published_at"]].copy()
    out["score"] = scores
    return out


def _score_claude(filings: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Per-filing forward-return confidence from claude-sonnet-4-6 (-1..+1).

    Requires ANTHROPIC_API_KEY (env or .env). Uses prompt caching on the shared
    instruction block so only each filing's text is billed at full rate.
    """
    import json
    import anthropic
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass

    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set (no .env, not in environment). "
            "module_01c-iii (Claude) cannot run until the key is provided.")

    client = anthropic.Anthropic()
    system = [{
        "type": "text",
        "text": (
            "You are a sell-side equity analyst. You read the text of a single "
            "SEC Form 8-K filing and estimate how the stock will move over the "
            "next ~30 trading days based ONLY on the filing's content (events, "
            "tone, risk language). Reason briefly, then output a JSON object "
            "exactly like {\"score\": <float -1..1>, \"reason\": \"<8 words>\"} "
            "where score = +1 strongly bullish, 0 neutral, -1 strongly bearish. "
            "Do not use any knowledge of what actually happened after the filing."
        ),
        "cache_control": {"type": "ephemeral"},   # cache the shared instructions
    }]

    scores = []
    for _, row in filings.iterrows():
        text = filing_body(row.get("full_text") or "")[:8000]
        try:
            msg = client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=200,
                system=system,
                messages=[{"role": "user",
                           "content": f"8-K filing text:\n\"\"\"\n{text}\n\"\"\""}],
            )
            raw = msg.content[0].text
            s = float(json.loads(raw[raw.find("{"):raw.rfind("}") + 1])["score"])
            scores.append(max(-1.0, min(1.0, s)))
        except Exception as e:
            print(f"[01c-claude] parse/call error: {e}; scoring 0.0")
            scores.append(0.0)

    out = filings[["published_at"]].copy()
    out["score"] = scores
    return out


def _get_scores(ticker: str, scorer: str) -> pd.DataFrame:
    """Load cached per-filing scores, or compute+cache them. Cols: published_at, score."""
    cache = Path(_CACHE_DIR) / "edgar" / f"{ticker}_01c_{scorer}_body.parquet"
    if cache.exists():
        print(f"[module_01c:{scorer}] loading cached scores {cache}")
        return pd.read_parquet(cache)

    filings = _load_cache("edgar", ticker).copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings = filings.sort_values("published_at")
    print(f"[module_01c:{scorer}] scoring {len(filings)} {ticker} filings...")

    if scorer in MODEL_DIRS:
        out = _score_transformer(filings, MODEL_DIRS[scorer])
    elif scorer == "claude":
        out = _score_claude(filings, ticker)
    else:
        raise ValueError(f"unknown scorer '{scorer}'")

    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cache, index=False)
    print(f"[module_01c:{scorer}] cached -> {cache}")
    return out


# ---------------------------------------------------------------------------
# Signal table + strategy (identical structure to module_01a / 01b)
# ---------------------------------------------------------------------------

def _build_signal_table(scores, trading_index, lookback_days, spike_threshold):
    if scores.empty:
        return pd.DataFrame({"model_signal": 0.0, "freq_signal": 0.0, "composite": 0.0},
                            index=trading_index)
    scores = scores.copy()
    scores["published_at"] = pd.to_datetime(scores["published_at"])
    scores = scores.sort_values("published_at")

    model_scores, counts = [], []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        mask = (scores["published_at"] < date) & (scores["published_at"] >= window_start)
        recent = scores[mask]
        counts.append(len(recent))
        model_scores.append(float(recent["score"].mean()) if not recent.empty else 0.0)

    sig = pd.DataFrame({"count": counts, "model_signal": model_scores}, index=trading_index)
    shifted = sig["count"].shift(1)
    base_mean = shifted.expanding().mean().fillna(0)
    base_std = shifted.expanding().std().fillna(1).replace(0, 1)
    z = (sig["count"] - base_mean) / base_std
    sig["freq_signal"] = np.where(z > spike_threshold, -1.0, 0.0)
    sig["composite"] = sig["model_signal"] + sig["freq_signal"]
    return sig[["model_signal", "freq_signal", "composite"]]


def make_strategy(
    ticker: str,
    data: pd.DataFrame,
    scorer: str = "finbert",
    lookback_days: int = 30,
    spike_threshold: float = 1.5,
    initial_capital: float = 100_000.0,
    capital_fraction: float = 0.95,
    neutral_fraction: float = 1.0,
):
    """Build a BacktestEngine strategy for module_01c.

    scorer: "finbert" (01c-i) | "distilbert" (01c-ii) | "claude" (01c-iii)
    All other behaviour matches module_01a/01b for a fair comparison.
    """
    scores = _get_scores(ticker, scorer)
    signals = _build_signal_table(scores, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
