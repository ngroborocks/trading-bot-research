"""
module_04_tfidf.py — EDGAR signal from a TF-IDF + Logistic Regression model.

Loads models/tfidf_lr_04/model.joblib (trained by train_module_04.py) and scores
each 8-K: score = P(bullish) - P(bearish). Same composite framework as 01a/01c
(model_signal + filing-frequency-spike detector), same position logic, so it is
directly comparable to the keyword (01a) and transformer (01c) EDGAR signals.

Per-filing scores cached to data/news/edgar/{ticker}_04_tfidf.parquet.
CPU only (sklearn) — no GPU.
"""

import numpy as np
import pandas as pd
import joblib
from pathlib import Path

from modules.news_loader import _load_cache

MODEL_PATH = Path("models/tfidf_lr_04/model.joblib")


def _get_scores(ticker: str) -> pd.DataFrame:
    cache = Path(f"data/news/edgar/{ticker}_04_tfidf.parquet")
    if cache.exists():
        return pd.read_parquet(cache)
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} missing. Run: python train_module_04.py")

    filings = _load_cache("edgar", ticker).copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings = filings.sort_values("published_at")

    pipe = joblib.load(MODEL_PATH)
    classes = list(pipe.named_steps["clf"].classes_)   # [0,1,2] = bear,neut,bull
    bear_i, bull_i = classes.index(0), classes.index(2)
    proba = pipe.predict_proba(filings["full_text"].fillna(""))
    scores = proba[:, bull_i] - proba[:, bear_i]

    out = filings[["published_at"]].copy()
    out["score"] = scores
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cache, index=False)
    return out


def _build_signal_table(scores, trading_index, lookback_days, spike_threshold):
    if scores.empty:
        return pd.DataFrame({"model_signal": 0.0, "freq_signal": 0.0, "composite": 0.0},
                            index=trading_index)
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


def make_strategy(ticker, data, lookback_days=30, spike_threshold=1.5,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    scores = _get_scores(ticker)
    signals = _build_signal_table(scores, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
