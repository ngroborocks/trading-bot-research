"""
module_01b_edgar_finbert.py — FinBERT EDGAR 8-K signal (ML-based sentiment)

Replaces keyword matching (module_01a) with FinBERT transformer sentiment scoring.

Two signals combined at each trading day:

  1. FinBERT sentiment (ML)
     For each filing published before date D: run FinBERT on the filing BODY (from the
     first "Item N.NN" heading onward — modules/edgar_text.filing_body; T26 fix for
     Finding 81, where the first 512 tokens were always the SEC cover page).
     FinBERT outputs {negative, neutral, positive} with a confidence for the top label.
     Convert to [-1, 1] score:
       - negative  → score = -confidence
       - positive  → score = +confidence
       - neutral   → score = 0
     Aggregate: mean of all filing scores in trailing 30-day window.

  2. Filing frequency spike (same as module_01a)
     Detect z-score > 1.5 in 30-day filing counts → bearish (-1).

Composite = bert_sentiment + freq_signal
  < -0.1  → flat (0)          (bearish: exit)
  else    → neutral_position  (stay invested; two-state rule, same as module_01a)

FinBERT scores are cached in data/news/edgar/{ticker}_finbert.parquet to avoid
re-running inference every time.

Usage:
    from modules.strategies.long_term.module_01b_edgar_finbert import make_strategy
    from modules.backtest_engine import BacktestEngine
    from modules.data_loader import load
    from modules.news_loader import fetch_edgar

    fetch_edgar("AAPL")                    # one-time cache population (~3 min)
    data = load("AAPL")
    engine = BacktestEngine()
    engine.run(data, make_strategy("AAPL", data, initial_capital=100_000), warmup_periods=30)
    print(engine.calculate_metrics())
"""

import os
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "1")   # 4070 Ti only; hide the 5090 (same as module_01c)
import numpy as np
import pandas as pd
import torch
from pathlib import Path
from transformers import pipeline
from modules.news_loader import _load_cache, _CACHE_DIR
from modules.edgar_text import filing_body

# Initialize FinBERT pipeline (runs on GPU if available)
_finbert = None

def _get_finbert_pipeline():
    """Lazy-load FinBERT transformer pipeline (GPU-accelerated if available)."""
    global _finbert
    if _finbert is None:
        print("[module_01b] Loading FinBERT from HuggingFace (first run ~5 sec)...")
        device = 0 if torch.cuda.is_available() else -1   # explicit: never let transformers auto-pick a GPU
        _finbert = pipeline("sentiment-analysis", model="ProsusAI/finbert", device=device)
    return _finbert


def _finbert_score(text: str, max_length: int = 512) -> float:
    """
    Run FinBERT on filing text. Returns sentiment score in [-1, 1].

    FinBERT outputs {negative, neutral, positive} with a confidence for the top label.
    - If top label is negative: score = -confidence
    - If top label is positive: score = +confidence
    - If top label is neutral:  score = 0

    Scores the filing body (first Item heading onward), truncated by the tokenizer to
    512 tokens. Before T26 the first 2,048 chars were used — always the SEC cover page.
    """
    text = filing_body(text)
    if not text:
        return 0.0

    finbert = _get_finbert_pipeline()

    try:
        results = finbert(text, truncation=True, max_length=max_length)
        label = results[0]["label"].lower()
        score = results[0]["score"]

        if label == "negative":
            return -score
        elif label == "positive":
            return score
        else:  # neutral
            return 0.0
    except Exception as e:
        print(f"[module_01b] FinBERT error on text: {e}")
        return 0.0


def _get_cache_path(ticker: str) -> Path:
    """Return path to FinBERT scores cache for ticker (repo-anchored, not CWD-relative)."""
    cache_dir = Path(_CACHE_DIR) / "edgar"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / f"{ticker}_finbert.parquet"


def _compute_finbert_scores(filings: pd.DataFrame) -> pd.DataFrame:
    """
    Compute and cache FinBERT sentiment scores for filings DataFrame.

    Reads from ticker-specific cache if it exists. If not, runs FinBERT on all
    filings and saves cache for future runs.

    Returns DataFrame with columns: published_at, full_text, finbert_score
    """
    filings = filings.copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings = filings.sort_values("published_at")

    # Compute FinBERT scores for each filing
    print(f"[module_01b] Running FinBERT on {len(filings)} filings (GPU)...")
    scores = []
    for n, (_, row) in enumerate(filings.iterrows(), start=1):
        score = _finbert_score(row.get("full_text", ""))
        scores.append(score)
        if n % 50 == 0:
            print(f"  {n}/{len(filings)} complete")

    filings["finbert_score"] = scores
    return filings[["published_at", "full_text", "finbert_score"]]


def _build_signal_table(
    filings: pd.DataFrame,
    trading_index: pd.DatetimeIndex,
    lookback_days: int,
    spike_threshold: float,
) -> pd.DataFrame:
    """
    Pre-compute composite signal for every date in trading_index.

    No look-ahead: at each date D, only filings with published_at < D are used.
    Frequency baseline uses expanding window shifted by 1 period.

    Returns DataFrame indexed by trading_index with columns:
        bert_signal  — mean FinBERT score of recent filings, in [-1, 1]
        freq_signal  — 0 normally, -1 on a filing spike
        composite    — bert_signal + freq_signal
    """
    if filings.empty:
        return pd.DataFrame(
            {"bert_signal": 0.0, "freq_signal": 0.0, "composite": 0.0},
            index=trading_index,
        )

    filings = filings.copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings = filings.sort_values("published_at")

    bert_scores = []
    counts = []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        mask = (filings["published_at"] < date) & (filings["published_at"] >= window_start)
        recent = filings[mask]
        counts.append(len(recent))
        if not recent.empty:
            bert_scores.append(float(recent["finbert_score"].mean()))
        else:
            bert_scores.append(0.0)

    sig = pd.DataFrame(
        {"count": counts, "bert_signal": bert_scores},
        index=trading_index,
    )

    # Expanding baseline — shift(1) so each day's baseline excludes itself
    shifted = sig["count"].shift(1)
    base_mean = shifted.expanding().mean().fillna(0)
    base_std = shifted.expanding().std().fillna(1).replace(0, 1)

    z = (sig["count"] - base_mean) / base_std
    sig["freq_signal"] = np.where(z > spike_threshold, -1.0, 0.0)
    sig["composite"] = sig["bert_signal"] + sig["freq_signal"]

    return sig[["bert_signal", "freq_signal", "composite"]]


def make_strategy(
    ticker: str,
    data: pd.DataFrame,
    lookback_days: int = 30,
    spike_threshold: float = 1.5,
    initial_capital: float = 100_000.0,
    capital_fraction: float = 0.95,
    neutral_fraction: float = 1.0,
):
    """
    Build and return a strategy function ready for BacktestEngine.run().

    FinBERT scores are pre-computed for every filing, then aggregated into
    daily signals for every date in data.index before the backtest loop starts.

    ticker           : must have EDGAR cache (run fetch_edgar(ticker) first)
    data             : the same OHLCV DataFrame you will pass to engine.run()
    lookback_days    : trailing calendar-day window for filing signals
    spike_threshold  : z-score above which filing count is called a spike
    initial_capital  : match what you pass to BacktestEngine (default 100_000)
    capital_fraction : fraction of capital deployed when fully invested
    neutral_fraction : fraction of full_position held when signal is neutral.

    Signal logic:
        composite < -0.1  → 0 shares            (bearish: exit)
        composite >= -0.1 → neutral_position    (neutral/bullish: hold default)
    """
    filings = _load_cache("edgar", ticker)
    if filings.empty:
        print(f"[module_01b] WARNING: no EDGAR cache for {ticker}. "
              f"Run fetch_edgar('{ticker}') first. Strategy will return 0.")

    # Load or compute FinBERT scores
    cache_path = _get_cache_path(ticker)
    if cache_path.exists():
        print(f"[module_01b] Loading cached FinBERT scores from {cache_path}")
        filings_with_scores = pd.read_parquet(cache_path)
    else:
        print(f"[module_01b] Cache miss. Computing FinBERT scores for {ticker}...")
        filings_with_scores = _compute_finbert_scores(filings)
        print(f"[module_01b] Saving cache to {cache_path}")
        filings_with_scores.to_parquet(cache_path)

    signals = _build_signal_table(filings_with_scores, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
