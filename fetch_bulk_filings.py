"""
fetch_bulk_filings.py — resumable bulk EDGAR 8-K / Form-4 fetch for the S&P 500 (W1.3/W1.4).

Reuses the per-ticker fetchers (news_loader.fetch_edgar, module_15.fetch_form4), which
cache to data/news/{edgar,form4}/{ticker}.parquet and self-skip when cached. SEC rate
limit ~10 req/s; this is slow (the full 500-name run is a MULTI-SESSION job — kill and
re-run anytime, it resumes from the cache). SURVIVORSHIP CAVEAT: universe is today's
members (see universe_loader); any universe-wide result must say so.

Usage: python fetch_bulk_filings.py edgar [N]    # first N uncached (omit N = all)
       python fetch_bulk_filings.py form4 [N]
"""
import sys
import time
from pathlib import Path

from modules.universe_loader import tickers as universe_tickers

MODE = sys.argv[1] if len(sys.argv) > 1 else "edgar"
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else None
SUBDIR = {"edgar": "data/news/edgar", "form4": "data/news/form4"}[MODE]

if MODE == "edgar":
    from modules.news_loader import fetch_edgar as fetch
else:
    from modules.strategies.altdata.module_15_insider import fetch_form4 as fetch


def main():
    todo = [t for t in universe_tickers() if not Path(f"{SUBDIR}/{t}.parquet").exists()]
    if LIMIT:
        todo = todo[:LIMIT]
    print(f"[{MODE}] {len(todo)} to fetch (rest cached)", flush=True)
    ok = fail = 0
    for i, t in enumerate(todo, 1):
        try:
            df = fetch(t)
            ok += 1
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} (ok={ok} fail={fail}) last={t} rows={len(df)}", flush=True)
        except Exception as e:
            fail += 1
            print(f"  {t}: FAIL {str(e)[:60]}", flush=True)
        time.sleep(0.2)
    print(f"[{MODE}] DONE: {ok} ok, {fail} failed", flush=True)


if __name__ == "__main__":
    main()
