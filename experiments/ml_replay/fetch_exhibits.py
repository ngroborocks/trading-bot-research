"""fetch_exhibits.py -- EX-99 exhibit text for the cached in-sample 8-K filings (P-E1, T25 step E).

module_01b / F81 scored only each filing's primaryDocument (cover page + Item 9.01 boilerplate).
This fetches, per filing already in data/news/edgar/{T}.parquet with published_at < 2024-01-01:
  1. the accession folder's index.json; every file named like /ex.?99/i (.htm/.html/.txt) is
     fetched, HTML-stripped and concatenated (cap 200k chars);
  2. if none is named that way, the full-submission .txt is parsed for <TYPE>EX-99* blocks
     (pre-2001 filings are single .txt submissions).
A filing with no EX-99 exhibit keeps full_text == "" (scores 0 = neutral in the replay).

Kill-safe: progress persists per chunk via scripts/chunked_run.py; re-run until it prints "done".
Output: experiments/ml_replay/data_exhibits/{T}.parquet (same schema as the EDGAR cache + n_exhibits,
exhibit_names, has_exhibit). Never writes into data/.

    venv\\Scripts\\python.exe experiments/ml_replay/fetch_exhibits.py --tickers GE AAPL
"""
import argparse
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from modules.news_loader import _EDGAR_HDR, _EDGAR_RATE, _load_cache, _strip_html  # noqa: E402
from scripts.chunked_run import run_to_completion  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent / "data_exhibits"
EX99_NAME = re.compile(r"ex.?99", re.I)
CAP = 200_000
HOLDOUT = pd.Timestamp("2024-01-01")


def _get(url):
    time.sleep(_EDGAR_RATE)
    return requests.get(url, headers=_EDGAR_HDR, timeout=60)


def _ex99_from_submission_txt(txt):
    """Extract EX-99* <DOCUMENT> blocks from a full-submission .txt."""
    names, parts = [], []
    for block in txt.split("<DOCUMENT>")[1:]:
        m = re.search(r"<TYPE>([^\s<]+)", block)
        if not m or not m.group(1).upper().startswith("EX-99"):
            continue
        fn = re.search(r"<FILENAME>([^\s<]+)", block)
        names.append(fn.group(1) if fn else m.group(1))
        body = re.search(r"<TEXT>(.*?)</TEXT>", block, re.S)
        parts.append(_strip_html(body.group(1) if body else block))
    return names, parts


def exhibits_for(url):
    """Deterministic per-filing fetch. Returns {names, text, status}."""
    folder = url.rsplit("/", 1)[0]
    r = _get(folder + "/index.json")
    if not r.ok:
        return {"names": [], "text": "", "status": r.status_code}
    items = [it["name"] for it in r.json().get("directory", {}).get("item", [])]
    names = sorted(n for n in items if EX99_NAME.search(n) and n.lower().endswith((".htm", ".html", ".txt")))
    parts = []
    for n in names:
        rr = _get(folder + "/" + n)
        if rr.ok:
            parts.append(_strip_html(rr.text))
    if not names:
        full = [n for n in items if re.fullmatch(r"\d{10}-\d{2}-\d{6}\.txt", n)]
        if full:
            rr = _get(folder + "/" + full[0])
            if rr.ok:
                names, parts = _ex99_from_submission_txt(rr.text)
    return {"names": names, "text": "\n\n".join(parts)[:CAP], "status": 200}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=["GE", "AAPL"])
    ap.add_argument("--chunk-seconds", type=int, default=150)
    args = ap.parse_args()
    OUT_DIR.mkdir(exist_ok=True)

    for ticker in args.tickers:
        filings = _load_cache("edgar", ticker).copy()
        filings["published_at"] = pd.to_datetime(filings["published_at"])
        filings = filings[filings["published_at"] < HOLDOUT].sort_values("published_at").reset_index(drop=True)
        urls = filings["url"].tolist()
        print(f"[exhibits] {ticker}: {len(urls)} in-sample filings")
        t0 = time.time()
        results = run_to_completion(urls, exhibits_for, OUT_DIR / f"{ticker}_fetch_state.json",
                                    chunk_seconds=args.chunk_seconds)
        out = filings.copy()
        out["full_text"] = [r["text"] for r in results]
        out["n_exhibits"] = [len(r["names"]) for r in results]
        out["exhibit_names"] = [";".join(r["names"]) for r in results]
        out["has_exhibit"] = out["n_exhibits"] > 0
        out["http_status"] = [r["status"] for r in results]
        out.to_parquet(OUT_DIR / f"{ticker}.parquet", index=False)
        cov = out["has_exhibit"].mean()
        print(f"[exhibits] {ticker}: done in {time.time()-t0:.0f}s -- {out['has_exhibit'].sum()}/{len(out)} "
              f"filings have an EX-99 exhibit ({cov:.0%}); median chars {int(out['full_text'].str.len().median())}; "
              f"non-200 index: {(out['http_status'] != 200).sum()}")


if __name__ == "__main__":
    main()
