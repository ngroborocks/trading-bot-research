"""
build_llm_testset.py — W2.1: labeled sentiment test set for the LLM benchmark.

Takes EDGAR filing excerpts + news headlines we already have, and attaches a WEAK label =
the sign of the document ticker's forward 5-day return (also stores 21-day). This is a weak
label: a single filing/headline does not determine the forward return, so absolute agreement
will sit near chance for ALL models. The benchmark uses it for RELATIVE ranking + JSON
validity + speed + cost, not as proof of predictive power.

Hold-out untouched: only pre-2024 documents are used (this is infra, not a strategy).
Parquet only. Output: data/llm_benchmark/test_set.parquet
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOLDOUT = pd.Timestamp("2024-01-01")
H1, H2 = 5, 21               # forward horizons (trading days)
N_TARGET = 200
SEED = 16
OUT = Path("data/llm_benchmark/test_set.parquet")

SOURCES = [
    ("edgar", "AAPL", "SEC filing excerpt"),
    ("edgar", "GE",   "SEC filing excerpt"),
    ("gdelt", "AAPL", "Headline"),
    ("nyt",   "AAPL", "Headline"),
]


def _price_close(ticker):
    df = pd.read_parquet(f"data/{ticker}.parquet")
    col = "Close" if "Close" in df.columns else ("close" if "close" in df.columns else None)
    if col is None:
        raise ValueError(f"no Close column in data/{ticker}.parquet: {list(df.columns)}")
    s = df[col].copy()
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def _fwd_return(close, d, h):
    idx = close.index.searchsorted(pd.Timestamp(d))
    if idx >= len(close) or idx + h >= len(close):
        return np.nan
    return float(close.iloc[idx + h] / close.iloc[idx] - 1.0)


def _doc_text(row, source):
    head = str(row.get("headline") or "").strip()
    if source == "edgar":
        body = str(row.get("full_text") or "").strip().replace("\n", " ")
        # EDGAR headlines are often generic ("8-K") -> prepend an informative body snippet
        snippet = body[:500]
        return (snippet or head)[:600]
    return head[:300]


def main():
    rng = np.random.RandomState(SEED)
    closes = {}
    rows = []
    for source, ticker, kind in SOURCES:
        path = Path(f"data/news/{source}/{ticker}.parquet")
        if not path.exists():
            print(f"  skip {source}/{ticker}: not cached")
            continue
        df = pd.read_parquet(path)
        df["published_at"] = pd.to_datetime(df["published_at"], utc=True).dt.tz_localize(None)
        df = df[df["published_at"] < HOLDOUT]
        if ticker not in closes:
            closes[ticker] = _price_close(ticker)
        close = closes[ticker]
        for _, r in df.iterrows():
            text = _doc_text(r, source)
            if not text or len(text) < 12:
                continue
            d = r["published_at"]
            f1 = _fwd_return(close, d, H1)
            if np.isnan(f1) or abs(f1) < 1e-6:
                continue
            rows.append({
                "source": source, "ticker": ticker, "kind": kind,
                "date": d.date().isoformat(), "text": text,
                "fwd_ret_5d": round(f1, 5),
                "fwd_ret_21d": round(_fwd_return(close, d, H2), 5),
                "label_dir": "up" if f1 > 0 else "down",
            })
    alldf = pd.DataFrame(rows)
    print(f"candidate docs (pre-2024): {len(alldf)}")

    # balanced sample: per source, ~equal up/down, summing to ~N_TARGET
    per_source = max(1, N_TARGET // alldf["source"].nunique())
    picks = []
    for src, g in alldf.groupby("source"):
        half = per_source // 2
        for lab, gg in g.groupby("label_dir"):
            take = min(half, len(gg))
            picks.append(gg.sample(take, random_state=rng))
    out = pd.concat(picks).sample(frac=1.0, random_state=rng).reset_index(drop=True)
    out.insert(0, "doc_id", [f"d{i:03d}" for i in range(len(out))])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT, index=False)
    print(f"saved {len(out)} docs -> {OUT}")
    print("by source:", out["source"].value_counts().to_dict())
    print("by label :", out["label_dir"].value_counts().to_dict())
    print("by ticker:", out["ticker"].value_counts().to_dict())


if __name__ == "__main__":
    main()
