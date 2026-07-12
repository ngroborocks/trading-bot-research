"""
build_data_manifest.py (T12) — inventory every Parquet cache under data/ with provenance.

Writes data/MANIFEST.md: per cache group — files, total rows, total size, date range, source,
and license/provenance note. Row counts come from Parquet metadata (fast, no full load); date
ranges are read from a sample of files per group (noted as such for the big universe group).

READ-ONLY: reads existing caches only. No fetching, no cleaning, no deletion.

Run from repo root:  venv\\Scripts\\python scripts/build_data_manifest.py
"""
import glob
import os
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

DATA = Path("data")
SAMPLE = 8  # files per group scanned for a date range

# category dir (relative to data/) -> (what it is, license/provenance note)
PROV = {
    ".": ("yfinance daily OHLCV — S&P 500 universe + AAPL/GE/SPY",
          "Yahoo Finance via yfinance; personal/research use per Yahoo terms, NOT for "
          "redistribution. SURVIVORSHIP CAVEAT: current S&P 500 membership (point-in-time "
          "membership is not free), so universe-wide backtests are survivorship-biased — the "
          "core study avoids this by using single-name sleeves + ETFs."),
    "intraday/1Min": ("1-minute OHLCV (intraday_loader)",
          "yfinance intraday (limited history window). Only AAPL/GE/SPY (+TSLA/NVDA late) have "
          "minute data — the intraday cost-wall study is confined to these names."),
    "news/edgar": ("SEC EDGAR 8-K filings (full text)",
          "SEC EDGAR (sec.gov) — U.S. government work, public domain. Fetched via "
          "news_loader.fetch_edgar under SEC fair-access (~10 req/s)."),
    "news/gdelt": ("GDELT article aggregation (AAPL)",
          "The GDELT Project — open data. AAPL-only; stands in for a paid full-web/WSJ scrape "
          "(documented substitution, DECISIONS.md D9)."),
    "news/nyt": ("NYT Article Search metadata (AAPL)",
          "NYT Article Search API — NYT terms; headline/abstract metadata only, not full text. "
          "AAPL-only."),
    "news/benzinga": ("Benzinga news headlines (2020-2023)",
          "Benzinga via API — provider terms; 2020-2023 window only (loud limitation in F09/F15)."),
    "news/form4": ("SEC Form-4 insider transactions",
          "SEC EDGAR — public domain. Feeds module_15 (F30, null)."),
    "news/trends": ("Google Trends search interest",
          "Google Trends (pytrends) — Google terms; a relative-interest index (0-100), not raw "
          "counts. Feeds module_14 (F29, null)."),
    "short_interest": ("Short-interest series (module_16)",
          "Exchange/FINRA-derived short interest; limited coverage (F31 null). See the fetch "
          "code for the exact endpoint; treat as best-effort, not point-in-time-audited."),
    "training": ("module_01c training labels",
          "Derived internally: EDGAR 8-K text + forward 30-day returns labeled -1/0/+1 "
          "(create_training_data.py). No external license."),
    "universe": ("S&P 500 membership list",
          "universe_loader — CURRENT membership only (survivorship caveat, as above)."),
    "llm_benchmark": ("F80 sentiment benchmark test set",
          "Derived internally from cached headlines for the Session-16 local-vs-Claude "
          "sentiment benchmark (F80)."),
}

SOCIAL_CAVEAT = """\
## Social sources (Reddit / StockTwits / YouTube / Twitter-X / TikTok / Instagram) — NO cached Parquet

There are **no cached social-media Parquet files** on disk, and that is deliberate, not a gap to
hide: there is no free historical content API for these sources, so the social modules are
**forward-only scaffolds** (F26-F28, F32, F44-F46, F60-F61) that raise rather than fabricate.

Provenance of the documented (un-run) routes, recorded for honesty:
- **Reddit** — Pushshift is dead post-2023; the documented route is **academic archives**
  (ArcticShift / Academic-Torrents / Pushshift mirrors) for r/WSB, r/stocks, r/investing 2020-2023.
  This is **research-archive data with a legality/provenance caveat** and must be labelled as such
  if ever used; it was never fetched.
- **StockTwits** — history is paid (keyless = Cloudflare 403); not fetched.
- **YouTube** — Data API v3 with `publishedBefore` is possible but carries a **loud
  survivorship-bias caveat** (only still-popular old videos are returnable); not fetched.
- **Twitter/X, TikTok, Instagram** — no free historical content API (X locked down 2023);
  permanently blocked.
"""


def nrows(path):
    try:
        return pq.ParquetFile(path).metadata.num_rows
    except Exception:
        return None


def date_range(path):
    try:
        df = pd.read_parquet(path)
    except Exception:
        return None, None
    idx = df.index
    if pd.api.types.is_datetime64_any_dtype(idx):
        return idx.min(), idx.max()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]) or c.lower() in (
                "date", "published_at", "datetime", "timestamp", "published"):
            try:
                s = pd.to_datetime(df[c], errors="coerce").dropna()
                if len(s):
                    return s.min(), s.max()
            except Exception:
                pass
    return None, None


def _fmt(d):
    return d.date().isoformat() if d is not None and not pd.isna(d) else "?"


def main():
    files = glob.glob("data/**/*.parquet", recursive=True)
    groups = defaultdict(list)
    for f in files:
        rel = os.path.relpath(f, "data").replace("\\", "/")
        d = os.path.dirname(rel) or "."
        groups[d].append(f)

    rows_out = []
    total_files = total_rows = total_bytes = 0
    for d in sorted(groups):
        fs = groups[d]
        grp_rows = sum(nrows(f) or 0 for f in fs)
        grp_bytes = sum(os.path.getsize(f) for f in fs)
        # date range from a sample (named majors first for the universe)
        pref = [f for f in fs if os.path.basename(f) in ("AAPL.parquet", "GE.parquet", "SPY.parquet")]
        sample = (pref + [f for f in fs if f not in pref])[:SAMPLE]
        mins, maxs = [], []
        for f in sample:
            lo, hi = date_range(f)
            if lo is not None:
                mins.append(lo)
            if hi is not None:
                maxs.append(hi)
        dr = f"{_fmt(min(mins)) if mins else '?'} .. {_fmt(max(maxs)) if maxs else '?'}"
        note = "(all files)" if len(fs) <= SAMPLE else f"(from {len(sample)}/{len(fs)}-file sample)"
        what, lic = PROV.get(d, ("(uncategorized)", "not determinable from repo"))
        rows_out.append((d, len(fs), grp_rows, grp_bytes, dr, note, what, lic))
        total_files += len(fs); total_rows += grp_rows; total_bytes += grp_bytes

    L = ["# data/MANIFEST.md — Parquet cache inventory + provenance",
         "",
         f"Generated by `scripts/build_data_manifest.py` (T12). **{total_files} Parquet files, "
         f"{total_rows:,} rows, {total_bytes/1e6:.1f} MB.** All caches are Parquet (never CSV/pickle). "
         "Row counts from Parquet metadata; date ranges from a per-group sample where noted.",
         "",
         "| Group (data/) | Files | Rows | Size | Date range | Source | License / provenance |",
         "|---|---:|---:|---:|---|---|---|"]
    for d, n, r, b, dr, note, what, lic in rows_out:
        L.append(f"| `{d}` | {n} | {r:,} | {b/1e6:.1f} MB | {dr} {note} | {what} | {lic} |")
    L += ["", SOCIAL_CAVEAT,
          "*Read-only inventory — no data was fetched, cleaned, or deleted. Regenerate with "
          "`venv\\Scripts\\python scripts/build_data_manifest.py`.*"]

    out = DATA / "MANIFEST.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:8]))
    print(f"... ({len(rows_out)} groups) -> {out}")


if __name__ == "__main__":
    main()
