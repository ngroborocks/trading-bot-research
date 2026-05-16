import io
import os
import time
import requests
import pandas as pd
import yfinance as yf

# Override at runtime by calling set_cache_dir() or setting TRADING_DATA_DIR env var.
# In Google Colab: set_cache_dir("/content/drive/MyDrive/trading-bot-data")
_CACHE_DIR = os.environ.get(
    "TRADING_DATA_DIR",
    os.path.join(os.path.dirname(__file__), "..", "data"),
)

_HOLDOUT_START = "2024-01-01"
_NASDAQ_URL    = "https://ftp.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
_OTHER_URL     = "https://ftp.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"


def set_cache_dir(path: str) -> None:
    """
    Point all loaders at a different directory — e.g. a mounted Google Drive path.
    Call this before any load() calls.

    Example (Google Colab):
        from modules.data_loader import set_cache_dir
        set_cache_dir("/content/drive/MyDrive/trading-bot-data")
    """
    global _CACHE_DIR
    _CACHE_DIR = path
    os.makedirs(path, exist_ok=True)


def load(ticker: str, *, include_holdout: bool = False) -> pd.DataFrame:
    """
    Return max available daily OHLCV history for ticker.

    Downloads once, caches as Parquet (data/<TICKER>.parquet).
    Subsequent calls read from cache — no network hit.

    By default strips 2024+ data (hold-out). Pass include_holdout=True
    only for final out-of-sample evaluation.
    """
    os.makedirs(_CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(_CACHE_DIR, f"{ticker.upper()}.parquet")

    if os.path.exists(cache_path):
        df = pd.read_parquet(cache_path)
        print(f"[data_loader] {ticker.upper()}: {len(df):,} rows from cache")
    else:
        print(f"[data_loader] Downloading {ticker.upper()} (max history)...")
        df = yf.download(ticker, period="max", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df.empty:
            raise ValueError(f"No data returned for ticker '{ticker}'")
        df.to_parquet(cache_path)
        print(f"[data_loader] Saved {len(df):,} rows to {cache_path}")

    if not include_holdout:
        df = df[df.index < _HOLDOUT_START]

    return df


def refresh(ticker: str) -> pd.DataFrame:
    """Delete cache and re-download."""
    path = os.path.join(_CACHE_DIR, f"{ticker.upper()}.parquet")
    if os.path.exists(path):
        os.remove(path)
    return load(ticker)


def get_all_tickers() -> list:
    """
    Fetch every US-listed ticker from NASDAQ's public symbol directory.
    Covers NASDAQ, NYSE, and AMEX (~8,000-10,000 symbols).
    """
    tickers = set()

    for url, symbol_col, test_col in [
        (_NASDAQ_URL, "Symbol",     "Test Issue"),
        (_OTHER_URL,  "ACT Symbol", "Test Issue"),
    ]:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        text = "\n".join(
            line for line in resp.text.strip().splitlines()
            if not line.startswith("File Creation Time")
        )
        df = pd.read_csv(io.StringIO(text), sep="|")
        df = df[df[test_col] == "N"]
        syms = (
            df[symbol_col].dropna().astype(str).str.strip()
            .str.replace(".", "-", regex=False)
        )
        tickers.update(syms.tolist())

    return sorted(t for t in tickers if t and len(t) <= 10 and t.replace("-", "").isalpha())


def download_universe(tickers: list = None, delay: float = 0.5) -> None:
    """
    Download and cache max-history OHLCV data for every ticker as Parquet.

    Resumable — skips already-cached tickers. Failed tickers written to
    data/failed_tickers.txt.

    WARNING: Full universe (~8,000-10,000 tickers). Expect 3-6 hours.
    With Parquet, total size ~500 MB–1 GB (vs 3-8 GB as CSV).
    Run overnight.
    """
    if tickers is None:
        print("[data_loader] Fetching full US ticker list...")
        tickers = get_all_tickers()
        print(f"[data_loader] {len(tickers):,} tickers found")

    os.makedirs(_CACHE_DIR, exist_ok=True)

    cached = {
        os.path.splitext(f)[0].upper()
        for f in os.listdir(_CACHE_DIR)
        if f.endswith(".parquet")
    }
    to_download = [t for t in tickers if t.upper() not in cached]
    print(f"[data_loader] {len(cached):,} cached — downloading {len(to_download):,} remaining")

    failed = []
    for i, ticker in enumerate(to_download, 1):
        try:
            df = yf.download(ticker, period="max", auto_adjust=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            if df.empty:
                failed.append(ticker)
            else:
                df.to_parquet(os.path.join(_CACHE_DIR, f"{ticker.upper()}.parquet"))
        except Exception:
            failed.append(ticker)

        if i % 500 == 0:
            print(f"[data_loader] {i:,}/{len(to_download):,} ({i/len(to_download):.0%}) — last: {ticker}")

        time.sleep(delay)

    with open(os.path.join(_CACHE_DIR, "failed_tickers.txt"), "w") as f:
        f.write("\n".join(failed))

    print(f"\n[data_loader] Done.  Downloaded: {len(to_download)-len(failed):,}  Failed: {len(failed):,}")
