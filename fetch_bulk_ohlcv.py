"""
fetch_bulk_ohlcv.py — bulk daily OHLCV for the S&P 500 universe (Session 13, W1.2).

Resumable: skips tickers already cached at data/{ticker}.parquet. Writes the
data_loader schema exactly: columns [Close, High, Low, Open, Volume], DatetimeIndex
named "Date", Volume int64. Caches FULL history (incl. 2024+ hold-out); data_loader
strips the hold-out on read. SURVIVORSHIP CAVEAT: see modules/universe_loader.py.

Usage: python fetch_bulk_ohlcv.py        (all uncached universe names)
       python fetch_bulk_ohlcv.py TLT GLD (specific tickers)
"""
import sys
import time
from pathlib import Path

import pandas as pd
import yfinance as yf

from modules.universe_loader import tickers as universe_tickers

COLS = ["Close", "High", "Low", "Open", "Volume"]
BATCH = 20


def _save(t: str, df: pd.DataFrame) -> bool:
    if df is None or df.empty:
        return False
    df = df.dropna(how="all")
    if not set(COLS).issubset(df.columns) or len(df) < 50:
        return False
    out = df[COLS].copy()
    out["Volume"] = out["Volume"].fillna(0).astype("int64")
    out.index = pd.to_datetime(out.index); out.index.name = "Date"
    out.to_parquet(f"data/{t}.parquet")
    return True


def fetch(tlist):
    todo = [t for t in tlist if not Path(f"data/{t}.parquet").exists()]
    print(f"fetching {len(todo)} of {len(tlist)} (rest cached)", flush=True)
    ok = fail = 0
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        try:
            data = yf.download(batch, period="max", auto_adjust=True,
                               group_by="ticker", threads=True, progress=False)
        except Exception as e:
            print(f"  batch {i//BATCH} download error: {str(e)[:60]}", flush=True)
            time.sleep(5); continue
        for t in batch:
            try:
                df = data[t] if len(batch) > 1 else data
                ok_t = _save(t, df)
                ok += ok_t; fail += (not ok_t)
            except Exception:
                fail += 1
        print(f"  {i+len(batch)}/{len(todo)} done (ok={ok} fail={fail})", flush=True)
        time.sleep(1.5)
    print(f"DONE: {ok} saved, {fail} failed/empty", flush=True)


if __name__ == "__main__":
    fetch(sys.argv[1:] if len(sys.argv) > 1 else universe_tickers())
