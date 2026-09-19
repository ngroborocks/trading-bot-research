"""
news_loader.py — fetch, cache, and serve historical news for backtesting.

Sources:
  edgar   — SEC 8-K filings (free, no key, exact timestamps)
  gdelt   — GDELT DOC API  (free, no key, global news)
  newsapi — NewsAPI.org     (requires NEWSAPI_KEY in .env)
  nyt     — NYT Article API (requires NYT_API_KEY in .env)

WSJ has no public API and scraping violates their ToS — not supported.

All fetch_* functions cache to data/news/{source}/{TICKER}.parquet (Parquet only, D5).
Call fetch_* once to populate cache, then get_news_before() during backtesting.
Note: GDELT's published_at is GDELT's *seen* date (first crawl), not the article's own date.
"""

import os
import re
import sys
import time
import requests
import pandas as pd

_CACHE_DIR  = os.path.join(
    os.environ.get("TRADING_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data")),
    "news",
)
_EDGAR_HDR  = {"User-Agent": "trading-bot-research neilgupta999@gmail.com"}
_EDGAR_RATE = 0.12   # ~8 req/s, under EDGAR's 10 req/s fair-use limit

_SCHEMA = ["source", "ticker", "published_at", "headline", "url", "full_text"]


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def _cache_path(source: str, ticker: str) -> str:
    d = os.path.join(_CACHE_DIR, source)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{ticker.upper()}.parquet")


_mem: dict = {}   # path -> (mtime_ns, size, DataFrame): so a bar loop does not re-read parquet per call (audit M6)


def _load_cache(source: str, ticker: str) -> pd.DataFrame:
    """Cached news for (source, ticker); empty schema frame if absent. Returns a private copy."""
    path = _cache_path(source, ticker)
    if not os.path.exists(path):
        return pd.DataFrame(columns=_SCHEMA)
    st = os.stat(path)
    key = (st.st_mtime_ns, st.st_size)
    hit = _mem.get(path)
    if hit is None or hit[0] != key:
        hit = (key, pd.read_parquet(path))
        _mem[path] = hit
    return hit[1].copy()


def _save_cache(df: pd.DataFrame, source: str, ticker: str, complete: bool = True) -> None:
    """Write the cache. complete=False writes a crash-safety `.partial.parquet` sidecar that
    _load_cache never reads, so an interrupted fetch is re-run instead of served as complete."""
    path = _cache_path(source, ticker)
    partial = path.replace(".parquet", ".partial.parquet")
    if not complete:
        df.to_parquet(partial, index=False)
        return
    df.to_parquet(path, index=False)
    if os.path.exists(partial):
        os.remove(partial)


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _fetch_url_text(url: str, headers: dict = None, cap: int = 50_000) -> str:
    try:
        r = requests.get(url, headers=headers or {}, timeout=30)
        if not r.ok:
            return ""
        return _strip_html(r.text)[:cap]
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# SEC EDGAR
# ---------------------------------------------------------------------------

def _get_cik(ticker: str) -> str:
    r = requests.get(
        "https://www.sec.gov/files/company_tickers.json",
        headers=_EDGAR_HDR, timeout=30,
    )
    r.raise_for_status()
    for entry in r.json().values():
        if entry["ticker"] == ticker.upper():
            return str(entry["cik_str"])
    raise ValueError(f"CIK not found for '{ticker}' — check the ticker is a US-listed stock")


def _collect_8k_metadata(blob: dict, ticker: str, cik: str) -> list:
    """Extract 8-K metadata from a submissions blob — no text fetches."""
    recent = blob.get("filings", {}).get("recent") or blob
    if not recent:
        return []
    rows = []
    for form, date_str, accession, primary_doc in zip(
        recent.get("form", []),
        recent.get("filingDate", []),
        recent.get("accessionNumber", []),
        recent.get("primaryDocument", []),
    ):
        if form != "8-K":
            continue
        acc = accession.replace("-", "")
        rows.append({
            "source":       "edgar",
            "ticker":       ticker.upper(),
            "published_at": pd.to_datetime(date_str),
            "headline":     f"8-K: {accession}",
            "url":          f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{primary_doc}",
            "full_text":    "",
        })
    return rows


def _progress(done: int, total: int, prefix: str, start_t: float) -> None:
    """Print an in-place progress bar with ETA."""
    width = 35
    filled = int(width * done / max(total, 1))
    bar = "=" * filled + "-" * (width - filled)
    pct = 100 * done // max(total, 1)
    elapsed = time.time() - start_t
    if done > 0:
        eta_s = int(elapsed / done * (total - done))
        eta = f" ~{eta_s // 60}m{eta_s % 60:02d}s left"
    else:
        eta = ""
    sys.stdout.write(f"\r{prefix} [{bar}] {done}/{total} ({pct}%){eta}   ")
    sys.stdout.flush()
    if done >= total:
        sys.stdout.write("\n")
        sys.stdout.flush()


def fetch_edgar(ticker: str, force_refresh: bool = False) -> pd.DataFrame:
    """
    Download all 8-K filings for a ticker from SEC EDGAR.
    Cached to data/news/edgar/{TICKER}.parquet after first run.

    Phase 1 — collect metadata from SEC submissions API (fast, a few seconds).
    Phase 2 — fetch full filing text with a progress bar (the slow part:
               ~0.12s per filing × hundreds of filings = several minutes).

    Saves partial results every 50 filings so a crash doesn't lose everything.
    Re-running without force_refresh=True reads from cache instantly.
    """
    cached = _load_cache("edgar", ticker)
    if not cached.empty and not force_refresh:
        print(f"[news/edgar] {ticker}: {len(cached):,} filings from cache")
        return cached

    cik = _get_cik(ticker)
    cik_padded = cik.zfill(10)
    print(f"[news/edgar] {ticker}: CIK={cik}, collecting filing metadata...")

    r = requests.get(
        f"https://data.sec.gov/submissions/CIK{cik_padded}.json",
        headers=_EDGAR_HDR, timeout=30,
    )
    r.raise_for_status()
    blob = r.json()

    # Phase 1: collect metadata from recent filings + all archive files (no text yet)
    rows = _collect_8k_metadata(blob, ticker, cik)
    archive_files = blob.get("filings", {}).get("files", [])
    for i, file_ref in enumerate(archive_files):
        time.sleep(_EDGAR_RATE)
        try:
            old_r = requests.get(
                f"https://data.sec.gov/submissions/{file_ref['name']}",
                headers=_EDGAR_HDR, timeout=30,
            )
            if old_r.ok:
                new_rows = _collect_8k_metadata(old_r.json(), ticker, cik)
                rows.extend(new_rows)
                print(f"[news/edgar] {ticker}: archive {i+1}/{len(archive_files)} "
                      f"— {len(new_rows)} more filings ({len(rows)} total)")
        except Exception as e:
            print(f"[news/edgar] {ticker}: archive {i+1} failed ({e.__class__.__name__}), skipping")

    if not rows:
        print(f"[news/edgar] {ticker}: no 8-K filings found")
        return pd.DataFrame(columns=_SCHEMA)

    # Deduplicate before fetching text
    seen, unique = set(), []
    for row in rows:
        if row["url"] not in seen:
            seen.add(row["url"])
            unique.append(row)
    rows = unique

    # Phase 2: fetch full text with progress bar — this is the slow part
    print(f"[news/edgar] {ticker}: fetching text for {len(rows)} filings "
          f"(~{len(rows) * _EDGAR_RATE / 60:.1f} min at rate limit)...")
    prefix = f"[news/edgar] {ticker}"
    start_t = time.time()
    for i, row in enumerate(rows):
        _progress(i + 1, len(rows), prefix, start_t)
        time.sleep(_EDGAR_RATE)
        try:
            row["full_text"] = _fetch_url_text(row["url"], headers=_EDGAR_HDR)
        except Exception:
            pass  # leave as empty string
        # Save partial results every 50 filings
        if (i + 1) % 50 == 0:
            partial = (
                pd.DataFrame(rows[: i + 1])
                .sort_values("published_at")
                .reset_index(drop=True)
            )
            _save_cache(partial, "edgar", ticker, complete=False)

    df = (
        pd.DataFrame(rows)
        .sort_values("published_at")
        .reset_index(drop=True)
    )
    _save_cache(df, "edgar", ticker)
    elapsed = time.time() - start_t
    print(f"[news/edgar] {ticker}: done — {len(df):,} filings saved "
          f"({elapsed / 60:.1f} min)")
    return df


# ---------------------------------------------------------------------------
# GDELT
# ---------------------------------------------------------------------------

def fetch_gdelt(
    query: str,
    start_date: str,
    end_date: str,
    ticker: str = None,
    fetch_full_text: bool = False,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """
    Search GDELT's DOC API for news matching query in [start_date, end_date].
    Free, no API key. Coverage starts 2015-02-19.

    Fetches in quarterly chunks (250 results each) and deduplicates by URL,
    giving up to ~8,000 articles for an 8-year window vs 250 for the old
    single-call approach. Saves partial progress every 5 chunks.

    query           : company name string e.g. "Apple" or "General Electric"
    start_date      : "YYYY-MM-DD"  (earlier than 2015-02-19 is clamped)
    end_date        : "YYYY-MM-DD"
    ticker          : used for caching and tagging rows
    fetch_full_text : fetch full article text from each URL (slow, often paywalled)
    force_refresh   : ignore cache and re-fetch

    Results cached to data/news/gdelt/{ticker}.parquet when ticker is given.
    """
    cache_key = ticker or re.sub(r"[^\w]", "_", query)
    cached = _load_cache("gdelt", cache_key)
    if not cached.empty and not force_refresh:
        print(f"[news/gdelt] {cache_key}: {len(cached):,} articles from cache")
        return cached

    gdelt_start = pd.Timestamp("2015-02-19")
    start_dt = max(pd.to_datetime(start_date), gdelt_start)
    end_dt   = pd.to_datetime(end_date)

    if start_dt > end_dt:
        print(f"[news/gdelt] date range pre-dates GDELT coverage (starts 2015-02-19)")
        return pd.DataFrame(columns=_SCHEMA)

    # Build quarterly chunks
    chunks, cursor = [], start_dt
    while cursor <= end_dt:
        chunk_end = min(cursor + pd.DateOffset(months=3) - pd.Timedelta(days=1), end_dt)
        chunks.append((cursor, chunk_end))
        cursor = chunk_end + pd.Timedelta(days=1)

    print(f"[news/gdelt] {cache_key}: fetching {len(chunks)} quarterly chunks "
          f"({start_dt.date()} to {end_dt.date()})...")

    rows, seen_urls = [], set()
    for i, (cs, ce) in enumerate(chunks):
        sys.stdout.write(
            f"\r[news/gdelt] {cache_key}: chunk {i+1}/{len(chunks)} "
            f"({cs.date()} to {ce.date()})   "
        )
        sys.stdout.flush()
        try:
            r = requests.get(
                "https://api.gdeltproject.org/api/v2/doc/doc",
                params={
                    "query":         query,
                    "mode":          "ArtList",
                    "maxrecords":    250,
                    "startdatetime": cs.strftime("%Y%m%d") + "000000",
                    "enddatetime":   ce.strftime("%Y%m%d") + "235959",
                    "format":        "json",
                },
                timeout=60,
            )
            if r.ok:
                for a in r.json().get("articles", []):
                    url = a.get("url", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)
                    full_text = ""
                    if fetch_full_text and url:
                        time.sleep(0.2)
                        full_text = _fetch_url_text(url)
                    rows.append({
                        "source":       "gdelt",
                        "ticker":       (ticker or query).upper(),
                        "published_at": pd.to_datetime(
                            a.get("seendate", ""), format="%Y%m%dT%H%M%SZ", errors="coerce"
                        ),
                        "headline":     a.get("title", ""),
                        "url":          url,
                        "full_text":    full_text,
                    })
        except Exception as e:
            print(f"\n[news/gdelt] chunk {i+1} failed ({e.__class__.__name__}), skipping")
        time.sleep(1.0)

        if ticker and (i + 1) % 5 == 0 and rows:
            partial = pd.DataFrame(rows).dropna(subset=["published_at"]).sort_values("published_at").reset_index(drop=True)
            _save_cache(partial, "gdelt", cache_key, complete=False)

    sys.stdout.write("\n")

    if not rows:
        return pd.DataFrame(columns=_SCHEMA)

    df = pd.DataFrame(rows).dropna(subset=["published_at"]).sort_values("published_at").reset_index(drop=True)
    if ticker:
        _save_cache(df, "gdelt", cache_key)
    print(f"[news/gdelt] {cache_key}: done — {len(df):,} articles")
    return df


# ---------------------------------------------------------------------------
# NewsAPI  (requires NEWSAPI_KEY in .env)
# ---------------------------------------------------------------------------

def fetch_newsapi(
    query: str,
    start_date: str,
    end_date: str,
    ticker: str = None,
    api_key: str = None,
) -> pd.DataFrame:
    """
    Fetch news from NewsAPI.org.
    Requires NEWSAPI_KEY in your .env — get a free key at newsapi.org.
    Free tier covers only the last 1 month; historical backtesting needs a paid plan.
    """
    api_key = api_key or os.environ.get("NEWSAPI_KEY")
    if not api_key:
        raise EnvironmentError(
            "NEWSAPI_KEY not set.\n"
            "  1. Go to https://newsapi.org and create a free account\n"
            "  2. Copy your key into .env as: NEWSAPI_KEY=your_key_here"
        )

    cache_key = ticker or re.sub(r"[^\w]", "_", query)
    cached = _load_cache("newsapi", cache_key)
    if not cached.empty:
        print(f"[news/newsapi] {cache_key}: {len(cached):,} articles from cache")
        return cached

    rows = []
    for page in range(1, 11):  # max 100 results (10 pages × 10)
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q":        query,
                "from":     start_date,
                "to":       end_date,
                "language": "en",
                "sortBy":   "publishedAt",
                "pageSize": 10,
                "page":     page,
                "apiKey":   api_key,
            },
            timeout=30,
        )
        r.raise_for_status()
        articles = r.json().get("articles", [])
        if not articles:
            break
        for a in articles:
            rows.append({
                "source":       "newsapi",
                "ticker":       (ticker or query).upper(),
                "published_at": pd.to_datetime(a.get("publishedAt")),
                "headline":     a.get("title", ""),
                "url":          a.get("url", ""),
                "full_text":    a.get("content", "") or a.get("description", ""),
            })
        time.sleep(0.2)

    if not rows:
        return pd.DataFrame(columns=_SCHEMA)

    df = pd.DataFrame(rows).sort_values("published_at")
    _save_cache(df, "newsapi", cache_key)
    print(f"[news/newsapi] {cache_key}: saved {len(df):,} articles")
    return df


# ---------------------------------------------------------------------------
# NYT  (requires NYT_API_KEY in .env)
# ---------------------------------------------------------------------------

def fetch_nyt(
    query: str,
    start_date: str,
    end_date: str,
    ticker: str = None,
    api_key: str = None,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """
    Fetch articles from the NYT Article Search API.
    Requires NYT_API_KEY in your .env — free at developer.nytimes.com.
    Coverage goes back to 1851.

    Paginates year-by-year (10 pages x 10 = up to 100 articles/year).
    A 30-year fetch uses ~300 API calls — within the 500/day free limit.
    Saves partial progress after each year so a crash doesn't lose work.

    query         : company name string e.g. "Apple" or "General Electric"
    start_date    : "YYYY-MM-DD"
    end_date      : "YYYY-MM-DD"
    ticker        : used for caching and tagging rows
    force_refresh : ignore cache and re-fetch
    """
    api_key = api_key or os.environ.get("NYT_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "NYT_API_KEY not set.\n"
            "  1. Go to https://developer.nytimes.com and create a free account\n"
            "  2. Create an app and enable 'Article Search API'\n"
            "  3. Copy your key into .env as: NYT_API_KEY=your_key_here"
        )

    cache_key = ticker or re.sub(r"[^\w]", "_", query)
    cached = _load_cache("nyt", cache_key)
    if not cached.empty and not force_refresh:
        print(f"[news/nyt] {cache_key}: {len(cached):,} articles from cache")
        return cached

    start_dt = pd.to_datetime(start_date)
    end_dt   = pd.to_datetime(end_date)
    years    = list(range(start_dt.year, end_dt.year + 1))

    print(f"[news/nyt] {cache_key}: fetching {len(years)} years "
          f"({start_dt.year}-{end_dt.year}), up to 100 articles/year...")

    all_rows = []
    for yr_idx, year in enumerate(years):
        yr_start = max(start_dt, pd.Timestamp(year, 1, 1))
        yr_end   = min(end_dt,   pd.Timestamp(year, 12, 31))
        yr_rows  = 0

        for page in range(10):  # 10 pages x 10 = up to 100 per year
            try:
                params = {
                    "q":          query,
                    "begin_date": yr_start.strftime("%Y%m%d"),
                    "end_date":   yr_end.strftime("%Y%m%d"),
                    "sort":       "oldest",
                    "fl":         "pub_date,headline,abstract,web_url,lead_paragraph",
                    "page":       page,
                    "api-key":    api_key,
                }
                r = requests.get(
                    "https://api.nytimes.com/svc/search/v2/articlesearch.json",
                    params=params, timeout=30,
                )
                while r.status_code == 429:   # retry the SAME page (a `continue` here would skip it)
                    print(f"\n[news/nyt] rate-limited, sleeping 60s and retrying page {page}...")
                    time.sleep(60)
                    r = requests.get(
                        "https://api.nytimes.com/svc/search/v2/articlesearch.json",
                        params=params, timeout=30,
                    )
                if not r.ok:
                    print(f"\n[news/nyt] {year} page {page} HTTP {r.status_code}, skipping year")
                    break
                docs = r.json().get("response", {}).get("docs", [])
                if not docs:
                    break
                for doc in docs:
                    all_rows.append({
                        "source":       "nyt",
                        "ticker":       (ticker or query).upper(),
                        "published_at": pd.to_datetime(doc.get("pub_date")),
                        "headline":     doc.get("headline", {}).get("main", ""),
                        "url":          doc.get("web_url", ""),
                        "full_text":    (doc.get("lead_paragraph") or "") + " " + (doc.get("abstract") or ""),
                    })
                    yr_rows += 1
                time.sleep(0.5)  # NYT: 5 req/s, 500/day free tier
            except Exception as e:
                print(f"\n[news/nyt] {year} page {page} failed ({e.__class__.__name__}), skipping")
                break

        print(f"[news/nyt] {cache_key}: {year} -- {yr_rows} articles "
              f"({yr_idx + 1}/{len(years)} years, {len(all_rows)} total)")

        if all_rows:
            partial = (
                pd.DataFrame(all_rows)
                .sort_values("published_at")
                .reset_index(drop=True)
            )
            _save_cache(partial, "nyt", cache_key, complete=False)

    if not all_rows:
        return pd.DataFrame(columns=_SCHEMA)

    df = pd.DataFrame(all_rows).sort_values("published_at").reset_index(drop=True)
    _save_cache(df, "nyt", cache_key)
    print(f"[news/nyt] {cache_key}: done -- {len(df):,} articles total")
    return df


# ---------------------------------------------------------------------------
# Unified backtest interface
# ---------------------------------------------------------------------------

def get_news_before(
    ticker: str,
    cutoff: pd.Timestamp,
    sources: tuple = ("edgar",),
) -> pd.DataFrame:
    """
    Return all cached news for ticker with published_at < cutoff.

    This is what strategy functions call during backtesting — it enforces
    the no-look-ahead rule by only returning news that existed at cutoff time.

    Only reads from cache. Call fetch_* functions first to populate.

    Example usage inside a strategy:
        def my_strategy(history, idx):
            cutoff = history.index[-1]
            news = get_news_before("AAPL", cutoff, sources=("edgar", "nyt"))
            recent = news[news["published_at"] > cutoff - pd.Timedelta(days=7)]
            signal = 1 if len(recent) > 2 else 0
            return signal * 100
    """
    frames = []
    for source in sources:
        cached = _load_cache(source, ticker)
        if not cached.empty:
            mask = pd.to_datetime(cached["published_at"]) < cutoff
            frames.append(cached[mask])

    if not frames:
        return pd.DataFrame(columns=_SCHEMA)

    return (
        pd.concat(frames, ignore_index=True)
        .sort_values("published_at")
        .reset_index(drop=True)
    )
