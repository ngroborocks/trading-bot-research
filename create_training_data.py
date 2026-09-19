"""
create_training_data.py — labeled training set for module_01c (EDGAR sentiment ML)

For each AAPL 8-K filing, compute the forward 30-trading-day stock return and
bucket it into a 3-class label:

    forward return  >  +5%   ->  +1  (bullish)
    forward return  in ±5%   ->   0  (neutral)
    forward return  <  -5%   ->  -1  (bearish)

These (filing_text, label) pairs are the supervised signal that 01c learns:
"does the language in this filing predict the next ~6 weeks of price action?"

Notes / fixes vs the original scratch version:
  - reads the real column `full_text` (not the non-existent `filing_text`)
  - writes Parquet, not CSV (project rule: Parquet only)
  - "now" = the first close STRICTLY AFTER the filing date (8-Ks are often filed after
    the close; using the filing day's own close leaked that day's move — audit C5, T26)
  - holdout-safe: prices come from data_loader.load() which strips >= 2024-01-01,
    so any filing without 30 future bars in-sample is dropped (None label)
  - single source of truth for labeling — train_module_01c.py imports build_labels()
"""

import pandas as pd
from pathlib import Path

from modules.data_loader import load

FORWARD_BARS = 30          # trading days ahead for the return horizon
THRESHOLD = 0.05           # +/-5% bucket edges
EDGAR_PATH = Path("data/news/edgar/AAPL.parquet")
OUT_PATH = Path("data/training/module_01c_labels.parquet")


def build_labels(ticker: str = "AAPL") -> pd.DataFrame:
    """Return DataFrame with columns: published_at, price_date, full_text, forward_return, label.

    Label is in {-1, 0, 1}. Rows without FORWARD_BARS of future price data
    (in the holdout-stripped price series) are dropped.
    """
    edgar_path = Path(f"data/news/edgar/{ticker}.parquet")
    if not edgar_path.exists():
        raise FileNotFoundError(f"EDGAR cache not found at {edgar_path}")

    filings = pd.read_parquet(edgar_path)
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings = filings.sort_values("published_at").reset_index(drop=True)

    prices = load(ticker)  # holdout enforced: index < 2024-01-01

    rows = []
    for _, row in filings.iterrows():
        filing_date = row["published_at"]
        after = prices[prices.index > filing_date]   # first bar strictly after the filing
        if len(after) <= FORWARD_BARS:        # need 30 bars strictly ahead
            continue
        price_now = float(after.iloc[0]["Close"])
        price_fwd = float(after.iloc[FORWARD_BARS]["Close"])
        fwd_ret = (price_fwd - price_now) / price_now

        if fwd_ret > THRESHOLD:
            label = 1
        elif fwd_ret < -THRESHOLD:
            label = -1
        else:
            label = 0

        rows.append({
            "published_at": filing_date,
            "price_date": after.index[0],
            "full_text": row.get("full_text", "") or "",
            "forward_return": fwd_ret,
            "label": label,
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = build_labels("AAPL")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_PATH, index=False)

    print(f"Labeled filings: {len(df)}  (saved -> {OUT_PATH})")
    print(f"Date range: {df['published_at'].min().date()} -> {df['published_at'].max().date()}")
    print("\nLabel distribution (-1 bearish / 0 neutral / +1 bullish):")
    print(df["label"].value_counts().sort_index().to_string())

    cutoff = pd.Timestamp("2016-01-01")
    print(f"\nTemporal split @ 2016-01-01:")
    print(f"  pre-2016 : {(df['published_at'] < cutoff).sum()} filings")
    print(f"  2016-2023: {(df['published_at'] >= cutoff).sum()} filings")

    print("\nSample row (most extreme bullish):")
    s = df.loc[df["forward_return"].idxmax()]
    print(f"  date={s['published_at'].date()}  label={s['label']:+d}  "
          f"fwd_30d_return={s['forward_return']:+.1%}")
    print(f"  full_text[:400]:\n{s['full_text'][:400]}")
