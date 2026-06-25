"""
benzinga_loader.py — historical news via the Alpaca News API (Benzinga-backed).

Unlike GDELT/NYT (daily-resolution), these items carry second-level timestamps,
which makes a true intraday news strategy possible (module_10) and expands the
long-term multi-source sentiment set (module_09).

Caches to data/news/benzinga/{ticker}.parquet with the standard news schema
(source, ticker, published_at, headline, url, full_text). The 'source' column
holds the originating outlet/wire (e.g. 'Benzinga', 'PRNewswire', 'Business
Wire') so module_08 can filter to press releases.
"""

import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

_CACHE_DIR = Path("data/news/benzinga")
_TAG = re.compile(r"<[^>]+>")


def _strip_html(s: str) -> str:
    return _TAG.sub(" ", s or "").replace("&nbsp;", " ").strip()


def fetch_benzinga(ticker: str, start: str = "2020-01-01", end: str = "2023-12-31",
                   force_refresh: bool = False) -> pd.DataFrame:
    """Fetch + cache all Alpaca/Benzinga news for ticker in [start, end]."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache = _CACHE_DIR / f"{ticker}.parquet"
    if cache.exists() and not force_refresh:
        return pd.read_parquet(cache)

    from dotenv import load_dotenv
    load_dotenv(".env")
    from alpaca.data.historical.news import NewsClient
    from alpaca.data.requests import NewsRequest

    client = NewsClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"))

    # alpaca-py auto-paginates internally up to `limit`; fetch year-by-year with a
    # large limit so no single year is truncated.
    rows = []
    for yr in range(int(start[:4]), int(end[:4]) + 1):
        y0 = datetime(yr, 1, 1, tzinfo=timezone.utc)
        y1 = datetime(yr, 12, 31, 23, 59, tzinfo=timezone.utc)
        req = NewsRequest(symbols=ticker, start=y0, end=y1, limit=50000, include_content=True)
        items = client.get_news(req).data["news"]
        for n in items:
            rows.append({
                "source": (n.source or "Benzinga"),
                "ticker": ticker,
                "published_at": pd.to_datetime(n.created_at, utc=True).tz_localize(None),
                "headline": n.headline or "",
                "url": n.url or "",
                "full_text": (n.headline or "") + ". " + _strip_html(getattr(n, "content", ""))[:1500],
            })
        print(f"[benzinga] {ticker} {yr}: {len(items)} items")
        time.sleep(0.1)

    df = pd.DataFrame(rows).drop_duplicates(subset=["url"]).sort_values("published_at")
    df.to_parquet(cache, index=False)
    print(f"[benzinga] {ticker}: cached {len(df)} items -> {cache}")
    return df


if __name__ == "__main__":
    import sys
    fetch_benzinga(sys.argv[1] if len(sys.argv) > 1 else "AAPL")
