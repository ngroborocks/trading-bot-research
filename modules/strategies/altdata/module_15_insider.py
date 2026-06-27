"""
module_15_insider.py — SEC Form 4 insider open-market BUY clusters (alt-data).

Hypothesis: when several distinct insiders make OPEN-MARKET PURCHASES of their
own company's stock within a short window, that cluster of "informed" buying is
a bullish signal (insiders sell for many reasons but buy for one — they think
the stock is cheap). We test whether holding the stock during a cluster window
beats buy-and-hold.

Data
----
SEC Form 4 filings (statement of changes in beneficial ownership) ARE
historically available, for free, via EDGAR:
  1. CIK lookup            — reuse modules.news_loader._get_cik (company_tickers.json)
  2. Submissions API       — https://data.sec.gov/submissions/CIK{cik10}.json
                             lists every filing (form, date, accession, primaryDoc);
                             older filings are paged in filings.files[*] archives.
  3. Per-filing detail XML  — each Form 4's raw ownership XML at
        https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{doc}.xml
     We parse <nonDerivativeTransaction> rows and keep only transactionCode == "P"
     (open-market purchase). Codes seen on large caps are dominated by S (sale),
     M (option exercise), F (tax withholding), A (grant), G (gift) — genuine P
     purchases are RARE (see caveats).

Transaction-level rows are cached to data/news/form4/{TICKER}.parquet with schema:
    ticker, filing_date, transaction_date, code, shares, price, acquired_disposed,
    insider, accession
(ALL non-derivative transactions are cached, not just P, so the cache is reusable;
the strategy filters to code=="P" itself.)

Cluster signal (no look-ahead)
------------------------------
A "cluster" is >= MIN_INSIDERS DISTINCT insiders filing an open-market purchase
(code P) within a CLUSTER_WINDOW_DAYS calendar-day rolling window. The signal is
keyed on FILING_DATE (the date the purchase became PUBLIC), not the transaction
date, and the position is only taken from the day AFTER filing_date onward — a
filing dated D is treated as actionable strictly after D, so no look-ahead.
While inside a cluster's HOLD_DAYS window the strategy is long; otherwise flat
(neutral_fraction lets you stay invested by default if desired — default 0.0,
i.e. the strategy is ONLY long during insider-buy clusters).

Backtest
--------
Single ticker, BacktestEngine(100_000, 0.001, 0.0005), warmup 30, vs buy-and-hold
over the same rows. Results saved to results/module_15.json.

HONESTY / KNOWN CAVEAT
----------------------
Insiders at mega-cap, well-covered companies (AAPL, GE, ...) almost NEVER make
open-market PURCHASES — their acquisitions are option exercises (M) and RSU
grants (A); their open-market activity is overwhelmingly SELLING (S). So the P
signal for large caps is expected to be VERY SPARSE or empty, which would make a
cluster-based backtest impossible / meaningless. This module is built to detect
that honestly: if too few purchases / no clusters are found, it reports that and
does NOT fabricate a signal. Insider-buy clusters are a real, documented edge
mainly for SMALL/MID-cap and distressed names, not mega-caps.

Usage
-----
    from modules.strategies.altdata.module_15_insider import fetch_form4, run
    fetch_form4("AAPL")        # one-time cache populate (slow: per-filing XML)
    fetch_form4("GE")
    run()                      # backtests every ticker with a cache, writes JSON
"""

import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

import pandas as pd

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.news_loader import _EDGAR_HDR, _EDGAR_RATE, _get_cik, _progress

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

TICKERS = ["AAPL", "GE", "F"]          # F (Ford) optional 3rd name
FETCH_START = "2015-01-01"
FETCH_END = "2023-12-31"               # hold-out (2024+) never fetched/used

# Cluster definition
CLUSTER_WINDOW_DAYS = 30               # distinct insider buys within this window
MIN_INSIDERS = 2                       # >= this many DISTINCT insiders => cluster
HOLD_DAYS = 30                         # stay long this many days after a cluster

INITIAL_CAPITAL = 100_000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005
WARMUP = 30

_CACHE_DIR = os.path.join(
    os.environ.get("TRADING_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")),
    "news", "form4",
)
RESULTS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "results", "module_15.json"
)

_SCHEMA = [
    "ticker", "filing_date", "transaction_date", "code", "shares", "price",
    "acquired_disposed", "insider", "accession",
]


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

def _cache_path(ticker: str) -> str:
    os.makedirs(_CACHE_DIR, exist_ok=True)
    return os.path.join(_CACHE_DIR, f"{ticker.upper()}.parquet")


def load_form4(ticker: str) -> pd.DataFrame:
    """Return cached Form 4 transactions for ticker (empty frame if none)."""
    path = _cache_path(ticker)
    if os.path.exists(path):
        return pd.read_parquet(path)
    return pd.DataFrame(columns=_SCHEMA)


# ---------------------------------------------------------------------------
# Form 4 XML parsing
# ---------------------------------------------------------------------------

def _raw_xml_url(cik: str, accession: str, primary_doc: str) -> str:
    """Build the URL of the RAW ownership XML for a Form 4 filing.

    The submissions API's primaryDocument for a Form 4 is the STYLED renderer
    path, e.g. "xslF345X06/form4.xml" — the raw machine-readable XML lives at the
    same accession dir without the styling subfolder, i.e. ".../form4.xml".
    """
    accn = accession.replace("-", "")
    doc = primary_doc.split("/")[-1]            # strip any "xslF345X06/" prefix
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn}/{doc}"


def _parse_form4_xml(text: str, ticker: str, filing_date, accession: str) -> list:
    """Parse one Form 4 ownership XML into a list of non-derivative transaction
    rows. Returns [] on any parse failure (caller treats as no transactions)."""
    try:
        # Some filings declare a default namespace; strip it so plain tag paths work.
        cleaned = re.sub(r'\sxmlns="[^"]+"', "", text, count=1)
        root = ET.fromstring(cleaned)
    except Exception:
        return []

    insider = (root.findtext(".//reportingOwner/reportingOwnerId/rptOwnerName") or "").strip()
    rows = []
    for tx in root.findall(".//nonDerivativeTable/nonDerivativeTransaction"):
        code = (tx.findtext(".//transactionCoding/transactionCode") or "").strip()
        tdate = (tx.findtext(".//transactionDate/value") or "").strip()
        shares = tx.findtext(".//transactionAmounts/transactionShares/value")
        price = tx.findtext(".//transactionAmounts/transactionPricePerShare/value")
        ad = (tx.findtext(".//transactionAmounts/transactionAcquiredDisposedCode/value") or "").strip()
        rows.append({
            "ticker": ticker.upper(),
            "filing_date": pd.to_datetime(filing_date, errors="coerce"),
            "transaction_date": pd.to_datetime(tdate, errors="coerce"),
            "code": code,
            "shares": pd.to_numeric(shares, errors="coerce"),
            "price": pd.to_numeric(price, errors="coerce"),
            "acquired_disposed": ad,
            "insider": insider,
            "accession": accession,
        })
    return rows


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------

def _collect_form4_meta(blob: dict) -> list:
    """Extract (filing_date, accession, primaryDoc) for every Form 4 in a
    submissions blob (the 'recent' map or an archive file's map)."""
    recent = blob.get("filings", {}).get("recent") or blob
    out = []
    for form, date_str, accession, primary_doc in zip(
        recent.get("form", []),
        recent.get("filingDate", []),
        recent.get("accessionNumber", []),
        recent.get("primaryDocument", []),
    ):
        if form != "4":
            continue
        out.append((date_str, accession, primary_doc))
    return out


def fetch_form4(ticker: str, force_refresh: bool = False) -> pd.DataFrame:
    """Download & parse all Form 4 filings for ticker in [FETCH_START, FETCH_END].

    Phase 1 — list Form 4 filing metadata from the submissions API + archives.
    Phase 2 — fetch each filing's raw XML and parse its non-derivative
              transactions (the slow part: one request per filing at the EDGAR
              fair-use rate). Saves partial progress every 100 filings.

    Caches ALL non-derivative transactions to data/news/form4/{TICKER}.parquet.
    Re-running reads from cache unless force_refresh=True.
    """
    cached = load_form4(ticker)
    if not cached.empty and not force_refresh:
        n_p = int((cached["code"] == "P").sum())
        print(f"[form4] {ticker}: {len(cached):,} transactions from cache ({n_p} purchases)")
        return cached

    cik = _get_cik(ticker)
    cik_padded = cik.zfill(10)
    print(f"[form4] {ticker}: CIK={cik}, collecting Form 4 filing list...")

    r = requests.get(
        f"https://data.sec.gov/submissions/CIK{cik_padded}.json",
        headers=_EDGAR_HDR, timeout=30,
    )
    r.raise_for_status()
    blob = r.json()

    meta = _collect_form4_meta(blob)
    for i, file_ref in enumerate(blob.get("filings", {}).get("files", [])):
        time.sleep(_EDGAR_RATE)
        try:
            old_r = requests.get(
                f"https://data.sec.gov/submissions/{file_ref['name']}",
                headers=_EDGAR_HDR, timeout=30,
            )
            if old_r.ok:
                meta.extend(_collect_form4_meta(old_r.json()))
        except Exception as e:
            print(f"[form4] {ticker}: archive {i+1} failed ({e.__class__.__name__}), skipping")

    # Restrict to the development window BEFORE fetching XML (saves requests and
    # enforces the hold-out: 2024+ filings are never fetched).
    start_ts, end_ts = pd.Timestamp(FETCH_START), pd.Timestamp(FETCH_END)
    meta = [
        (d, a, p) for (d, a, p) in meta
        if start_ts <= pd.to_datetime(d, errors="coerce") <= end_ts
    ]
    # Dedupe by accession (recent + archive can overlap at the boundary).
    seen, unique = set(), []
    for d, a, p in meta:
        if a not in seen:
            seen.add(a)
            unique.append((d, a, p))
    meta = unique

    if not meta:
        print(f"[form4] {ticker}: no Form 4 filings in {FETCH_START}..{FETCH_END}")
        empty = pd.DataFrame(columns=_SCHEMA)
        empty.to_parquet(_cache_path(ticker), index=False)
        return empty

    print(f"[form4] {ticker}: fetching {len(meta)} Form 4 XMLs "
          f"(~{len(meta) * _EDGAR_RATE / 60:.1f} min at rate limit)...")
    prefix = f"[form4] {ticker}"
    start_t = time.time()
    rows = []
    for i, (date_str, accession, primary_doc) in enumerate(meta):
        _progress(i + 1, len(meta), prefix, start_t)
        time.sleep(_EDGAR_RATE)
        url = _raw_xml_url(cik, accession, primary_doc)
        try:
            rr = requests.get(url, headers=_EDGAR_HDR, timeout=30)
            if rr.ok:
                rows.extend(_parse_form4_xml(rr.text, ticker, date_str, accession))
        except Exception:
            pass  # leave this filing out
        if (i + 1) % 100 == 0 and rows:
            pd.DataFrame(rows).to_parquet(_cache_path(ticker), index=False)

    df = pd.DataFrame(rows, columns=_SCHEMA) if rows else pd.DataFrame(columns=_SCHEMA)
    if not df.empty:
        df = df.sort_values("filing_date").reset_index(drop=True)
    df.to_parquet(_cache_path(ticker), index=False)

    n_p = int((df["code"] == "P").sum()) if not df.empty else 0
    elapsed = time.time() - start_t
    print(f"[form4] {ticker}: done — {len(df):,} transactions, {n_p} open-market "
          f"PURCHASES (code P)  ({elapsed/60:.1f} min)")
    return df


# ---------------------------------------------------------------------------
# Cluster detection + strategy
# ---------------------------------------------------------------------------

def detect_clusters(df: pd.DataFrame) -> pd.DataFrame:
    """From cached Form 4 transactions, return open-market PURCHASE clusters.

    A cluster is a rolling CLUSTER_WINDOW_DAYS window (keyed on FILING_DATE)
    containing >= MIN_INSIDERS DISTINCT insiders with a code-'P' purchase. Returns
    a frame of the qualifying purchase rows with a 'cluster' flag; empty if none.
    """
    if df.empty:
        return df
    buys = df[df["code"] == "P"].copy()
    if buys.empty:
        return buys
    buys["filing_date"] = pd.to_datetime(buys["filing_date"])
    buys = buys.dropna(subset=["filing_date"]).sort_values("filing_date")

    cluster_dates = []
    fdates = buys["filing_date"].tolist()
    insiders = buys["insider"].tolist()
    for i, d in enumerate(fdates):
        window_start = d - pd.Timedelta(days=CLUSTER_WINDOW_DAYS)
        distinct = {
            insiders[j] for j in range(len(fdates))
            if window_start <= fdates[j] <= d
        }
        if len(distinct) >= MIN_INSIDERS:
            cluster_dates.append(d)
    buys["cluster"] = buys["filing_date"].isin(cluster_dates)
    return buys


def _build_signal(df: pd.DataFrame, trading_index: pd.DatetimeIndex) -> pd.Series:
    """Boolean per-trading-day: is the stock inside an insider-buy cluster's hold
    window? No look-ahead — a cluster filed on date D only turns the signal on for
    days STRICTLY AFTER D (position taken the day after the filing is public)."""
    sig = pd.Series(False, index=trading_index)
    buys = detect_clusters(df)
    if buys.empty:
        return sig
    cluster_filing_dates = buys.loc[buys["cluster"], "filing_date"].unique()
    for d in cluster_filing_dates:
        d = pd.Timestamp(d)
        # actionable strictly after the public filing date, for HOLD_DAYS
        mask = (trading_index > d) & (trading_index <= d + pd.Timedelta(days=HOLD_DAYS))
        sig.loc[mask] = True
    return sig


def make_strategy(ticker: str, data: pd.DataFrame, neutral_fraction: float = 0.0):
    """Strategy: long full position while inside an insider-buy cluster window,
    else hold neutral_fraction of a full position (default 0.0 = flat when no
    cluster). Returns a function ready for BacktestEngine.run()."""
    df = load_form4(ticker)
    signal = _build_signal(df, data.index)

    first_price = float(data["Close"].iloc[0])
    full_position = max(1, int(INITIAL_CAPITAL * 0.95 / first_price))
    neutral_position = int(full_position * neutral_fraction)

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        in_cluster = bool(signal.loc[date]) if date in signal.index else False
        return full_position if in_cluster else neutral_position

    return strategy


# ---------------------------------------------------------------------------
# Backtest helpers
# ---------------------------------------------------------------------------

def _buyhold_metrics(data: pd.DataFrame) -> dict:
    """Buy-and-hold over the SAME rows, through the same engine for a fair compare."""
    engine = BacktestEngine(INITIAL_CAPITAL, COMMISSION, SLIPPAGE)

    def bh(history, idx):
        first_price = float(data["Close"].iloc[0])
        return max(1, int(INITIAL_CAPITAL * 0.95 / first_price))

    engine.run(data, bh, warmup_periods=WARMUP)
    return engine.calculate_metrics()


def _clean(obj):
    """Recursively replace NaN/inf floats with None for clean JSON."""
    import math
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(tickers=None) -> dict:
    """Backtest the insider-cluster strategy on every ticker that has a Form 4
    cache, vs buy-and-hold. Writes results/module_15.json and returns the dict.

    Tickers with no cache are skipped with a note (call fetch_form4 first).
    Tickers with a cache but no purchase clusters are reported honestly with the
    purchase count and NO fabricated backtest.
    """
    tickers = tickers or TICKERS
    out = {
        "module": "module_15_insider",
        "description": "SEC Form 4 insider open-market BUY clusters as a bullish signal.",
        "params": {
            "fetch_start": FETCH_START,
            "fetch_end": FETCH_END,
            "cluster_window_days": CLUSTER_WINDOW_DAYS,
            "min_insiders": MIN_INSIDERS,
            "hold_days": HOLD_DAYS,
            "engine": {
                "initial_capital": INITIAL_CAPITAL,
                "commission": COMMISSION,
                "slippage": SLIPPAGE,
                "warmup": WARMUP,
            },
        },
        "tickers": {},
        "caveats": (
            "Insiders at mega-cap, well-covered firms (AAPL, GE) almost never make "
            "OPEN-MARKET PURCHASES (code P): their acquisitions are option exercises "
            "(M) and grants (A), and their open-market activity is overwhelmingly "
            "SELLING (S). The P-purchase signal for large caps is therefore expected "
            "to be very sparse or empty, making cluster backtests impossible/"
            "meaningless. Insider-BUY clusters are a documented edge mainly for "
            "small/mid-cap and distressed names, not mega-caps. No signal was "
            "fabricated where purchases were absent."
        ),
    }

    for ticker in tickers:
        df = load_form4(ticker)
        if df.empty and not os.path.exists(_cache_path(ticker)):
            out["tickers"][ticker] = {"status": "no_cache",
                                      "note": f"run fetch_form4('{ticker}') first"}
            print(f"[module_15] {ticker}: no Form 4 cache — skipping")
            continue

        n_tx = int(len(df))
        n_purchases = int((df["code"] == "P").sum()) if not df.empty else 0
        buys = detect_clusters(df)
        n_cluster_buys = int(buys["cluster"].sum()) if not buys.empty else 0
        n_distinct_buyers = int(df.loc[df["code"] == "P", "insider"].nunique()) if n_purchases else 0

        rec = {
            "n_transactions": n_tx,
            "n_open_market_purchases": n_purchases,
            "n_distinct_purchasing_insiders": n_distinct_buyers,
            "n_purchases_in_clusters": n_cluster_buys,
        }

        if n_purchases == 0:
            rec["status"] = "no_purchases"
            rec["note"] = ("No open-market purchases (code P) found — large-cap "
                           "insiders sell/exercise, they do not buy. No backtest.")
            out["tickers"][ticker] = rec
            print(f"[module_15] {ticker}: 0 open-market purchases — no signal possible")
            continue

        if n_cluster_buys == 0:
            rec["status"] = "purchases_but_no_clusters"
            rec["note"] = (f"{n_purchases} purchases exist but none form a cluster "
                           f"(>= {MIN_INSIDERS} distinct insiders within "
                           f"{CLUSTER_WINDOW_DAYS}d). No tradable signal.")
            out["tickers"][ticker] = rec
            print(f"[module_15] {ticker}: {n_purchases} purchases, no clusters — no signal")
            continue

        # We have clusters -> backtest.
        data = load(ticker)
        data = data[(data.index >= FETCH_START) & (data.index <= FETCH_END)]
        signal = _build_signal(df, data.index)
        n_long_days = int(signal.sum())

        engine = BacktestEngine(INITIAL_CAPITAL, COMMISSION, SLIPPAGE)
        engine.run(data, make_strategy(ticker, data), warmup_periods=WARMUP)
        strat_metrics = engine.calculate_metrics()
        bh_metrics = _buyhold_metrics(data)

        rec["status"] = "backtested"
        rec["n_cluster_windows"] = int(buys.loc[buys["cluster"], "filing_date"].nunique())
        rec["n_long_trading_days"] = n_long_days
        rec["data_span"] = {"start": str(data.index[0].date()),
                            "end": str(data.index[-1].date()),
                            "n_rows": int(len(data))}
        rec["strategy"] = strat_metrics
        rec["buyhold"] = bh_metrics
        out["tickers"][ticker] = rec
        print(f"[module_15] {ticker}: backtested — {n_cluster_buys} cluster buys, "
              f"{n_long_days} long days")

    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w") as f:
        json.dump(_clean(out), f, indent=2)
    print(f"[module_15] results -> {RESULTS_PATH}")
    return out


if __name__ == "__main__":
    # Populate caches for any ticker passed on the command line, else all defaults.
    args = sys.argv[1:]
    targets = args if args else TICKERS
    for t in targets:
        fetch_form4(t)
    run(targets)
