"""
intraday_loader.py — 1-minute (and sub-minute) OHLCV data via Alpaca.

Setup (one-time):
  1. Create a free account at https://alpaca.markets
  2. Go to Paper Trading → API Keys → Generate Key
  3. Add to your .env file:
       ALPACA_KEY=your_key_here
       ALPACA_SECRET=your_secret_here

Free tier gives access to IEX data (real quotes, ~2020 onwards for minute bars).
Paid tier ("Stocks Unlimited") gives SIP/CTA data back to ~2016.

True tick-by-tick data does not exist for free anywhere — 1-minute bars are
the practical standard for day-trading backtests in academic and professional research.

Storage warning:
  1-min bars for all US stocks (~10,000) over 2 years ≈ 500 GB–1 TB.
  Recommend downloading a focused universe for intraday strategies, not the full market.
"""

import os
import time
from datetime import datetime, timezone

import pandas as pd

_CACHE_DIR   = os.path.join(
    os.environ.get("TRADING_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data")),
    "intraday",
)
_HOLDOUT_START = datetime(2024, 1, 1, tzinfo=timezone.utc)


def _cache_path(ticker: str, interval: str) -> str:
    d = os.path.join(_CACHE_DIR, interval)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{ticker.upper()}.parquet")


def _get_client():
    """Return an authenticated Alpaca StockHistoricalDataClient."""
    api_key    = os.environ.get("ALPACA_KEY")
    secret_key = os.environ.get("ALPACA_SECRET")

    if not api_key or not secret_key:
        raise EnvironmentError(
            "Alpaca API keys not set.\n"
            "  1. Sign up free at https://alpaca.markets\n"
            "  2. Paper Trading -> API Keys -> Generate\n"
            "  3. Add to .env:\n"
            "       ALPACA_KEY=your_key\n"
            "       ALPACA_SECRET=your_secret"
        )

    from alpaca.data.historical import StockHistoricalDataClient
    return StockHistoricalDataClient(api_key, secret_key)


def load_intraday(
    ticker: str,
    interval: str = "1Min",
    start: str = "2020-01-01",
    end: str   = "2023-12-31",
    force_refresh: bool = False,
    include_holdout: bool = False,
) -> pd.DataFrame:
    """
    Return intraday OHLCV bars for ticker at the given interval.

    Cached to data/intraday/{interval}/{TICKER}.parquet after first download.
    2024+ data is stripped by default (hold-out rule).

    interval options: "1Min", "5Min", "15Min", "30Min", "1Hour"
    start / end     : "YYYY-MM-DD"

    Free Alpaca tier: IEX data, limited to ~2020 onwards for minute bars.
    Paid tier: SIP data, back to ~2016.
    """
    cache = _cache_path(ticker, interval)

    if os.path.exists(cache) and not force_refresh:
        df = pd.read_parquet(cache)
        print(f"[intraday] {ticker} {interval}: {len(df):,} bars from cache")
        if not include_holdout:
            df = df[df.index < _HOLDOUT_START]
        return df

    print(f"[intraday] {ticker} {interval}: downloading from Alpaca ({start} -> {end})...")

    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    from alpaca.data.enums import Adjustment

    _interval_map = {
        "1Min":  TimeFrame(1,  TimeFrameUnit.Minute),
        "5Min":  TimeFrame(5,  TimeFrameUnit.Minute),
        "15Min": TimeFrame(15, TimeFrameUnit.Minute),
        "30Min": TimeFrame(30, TimeFrameUnit.Minute),
        "1Hour": TimeFrame(1,  TimeFrameUnit.Hour),
    }
    if interval not in _interval_map:
        raise ValueError(f"interval must be one of {list(_interval_map)}")

    client = _get_client()
    request = StockBarsRequest(
        symbol_or_symbols=ticker.upper(),
        timeframe=_interval_map[interval],
        start=datetime.fromisoformat(start).replace(tzinfo=timezone.utc),
        end=datetime.fromisoformat(end).replace(tzinfo=timezone.utc),
        adjustment=Adjustment.ALL,   # split + dividend adjusted (raw default breaks splits)
    )

    bars = client.get_stock_bars(request)
    df = bars.df

    if df.empty:
        print(f"[intraday] {ticker}: no data returned — check ticker and date range")
        return df

    # Alpaca returns MultiIndex (symbol, timestamp) — drop symbol level
    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel(0)
    df.index = pd.to_datetime(df.index, utc=True)

    # Standardise column names to match daily loader (Close not close)
    df.columns = [c.capitalize() for c in df.columns]

    df.to_parquet(cache)
    print(f"[intraday] {ticker} {interval}: saved {len(df):,} bars")

    if not include_holdout:
        df = df[df.index < _HOLDOUT_START]
    return df


def load_intraday_rth(ticker: str, interval: str = "1Min", include_holdout: bool = False) -> pd.DataFrame:
    """Cached intraday bars prepared for backtesting:
      - tz-naive US/Eastern index (session-anchored logic in modules 05/06/07 assumes
        it; the BacktestEngine hold-out guard itself accepts tz-aware indexes since T25)
      - filtered to regular trading hours (09:30-16:00 ET), dropping the thin
        extended-hours bars that also break session-anchored VWAP.
    Used by modules 05/06/07.
    """
    df = load_intraday(ticker, interval=interval, include_holdout=include_holdout).copy()
    df.index = df.index.tz_convert("America/New_York").tz_localize(None)
    mins = df.index.hour * 60 + df.index.minute
    df = df[(mins >= 9 * 60 + 30) & (mins < 16 * 60)]
    return df.sort_index()


def download_intraday_universe(
    tickers: list,
    interval: str = "1Min",
    start: str = "2020-01-01",
    end: str   = "2023-12-31",
    delay: float = 0.3,
) -> None:
    """
    Download and cache intraday bars for a list of tickers.

    Skips already-cached tickers. Resumable.
    Logs failures to data/intraday/{interval}/failed.txt.

    Warning: 1-min bars for hundreds of stocks will take hours and many GB.
    Start with a small list (10-20 tickers) to verify things work first.
    """
    cached = {
        os.path.splitext(f)[0].upper()
        for f in os.listdir(os.path.join(_CACHE_DIR, interval))
        if f.endswith(".parquet")
    } if os.path.isdir(os.path.join(_CACHE_DIR, interval)) else set()

    to_download = [t for t in tickers if t.upper() not in cached]
    print(f"[intraday] {len(cached):,} cached, downloading {len(to_download):,} remaining")

    failed = []
    for i, ticker in enumerate(to_download, 1):
        try:
            load_intraday(ticker, interval=interval, start=start, end=end)
        except Exception as e:
            print(f"[intraday] FAILED {ticker}: {e}")
            failed.append(ticker)
        time.sleep(delay)
        if i % 50 == 0:
            print(f"[intraday] {i}/{len(to_download)} done")

    fail_path = os.path.join(_CACHE_DIR, interval, "failed.txt")
    os.makedirs(os.path.dirname(fail_path), exist_ok=True)
    with open(fail_path, "w") as f:
        f.write("\n".join(failed))

    print(f"\n[intraday] Done. {len(to_download)-len(failed):,} downloaded, {len(failed):,} failed.")
