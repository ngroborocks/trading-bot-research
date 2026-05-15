"""
features_loader.py — builds a wide feature DataFrame per ticker for strategy use.

Combines:
  - OHLCV                (data_loader)
  - Technical indicators (calculated: RSI, MACD, ATR, Bollinger, SMA50/200, rolling VWAP)
  - Fundamentals         (yfinance quarterly financials, forward-filled to daily)
  - Macro context        (VIX, 10yr yield, DXY, SPY — cached per session)
  - News sentiment       (VADER scores from news_loader cache, aggregated daily)

Usage:
    from modules.features_loader import load_features
    df = load_features("AAPL")          # all feature groups
    df = load_features("AAPL", groups=("ohlcv", "technicals"))  # subset

All columns are prefixed by group so they don't clash:
    tech_rsi14, tech_macd, fund_pe_ratio, macro_vix, sent_score, ...
"""

import os
import warnings
import numpy as np
import pandas as pd
import yfinance as yf

from modules.data_loader import load as load_ohlcv

_HOLDOUT_START = "2024-01-01"
_MACRO_TICKERS = {"macro_vix": "^VIX", "macro_10yr": "^TNX", "macro_dxy": "DX-Y.NYB"}
_macro_cache: dict[str, pd.Series] = {}   # session-level cache — re-used across tickers


# ---------------------------------------------------------------------------
# Technical indicators  (all calculated from OHLCV, no external data)
# ---------------------------------------------------------------------------

def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain  = delta.clip(lower=0).rolling(period).mean()
    loss  = (-delta.clip(upper=0)).rolling(period).mean()
    return (100 - 100 / (1 + gain / loss)).rename("tech_rsi14")


def _add_technicals(df: pd.DataFrame) -> pd.DataFrame:
    c = df["Close"]
    h, l, v = df["High"], df["Low"], df["Volume"]

    # Trend
    df["tech_sma50"]  = c.rolling(50).mean()
    df["tech_sma200"] = c.rolling(200).mean()
    df["tech_rsi14"]  = _rsi(c)

    # MACD
    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    df["tech_macd"]        = ema12 - ema26
    df["tech_macd_signal"] = df["tech_macd"].ewm(span=9, adjust=False).mean()
    df["tech_macd_hist"]   = df["tech_macd"] - df["tech_macd_signal"]

    # Volatility — ATR
    tr = pd.concat([
        h - l,
        (h - c.shift()).abs(),
        (l - c.shift()).abs(),
    ], axis=1).max(axis=1)
    df["tech_atr14"] = tr.rolling(14).mean()

    # Bollinger Bands (20-day)
    sma20 = c.rolling(20).mean()
    std20 = c.rolling(20).std()
    df["tech_bb_upper"]  = sma20 + 2 * std20
    df["tech_bb_lower"]  = sma20 - 2 * std20
    df["tech_bb_width"]  = (df["tech_bb_upper"] - df["tech_bb_lower"]) / sma20

    # Rolling VWAP (20-day) — daily approximation
    typical = (h + l + c) / 3
    df["tech_vwap20"] = (typical * v).rolling(20).sum() / v.rolling(20).sum()

    # Volume trend
    df["tech_vol_ratio"] = v / v.rolling(20).mean()

    return df


# ---------------------------------------------------------------------------
# Fundamentals  (quarterly financials forward-filled to daily)
# ---------------------------------------------------------------------------

def _load_fundamentals(ticker: str) -> pd.DataFrame:
    """
    Pull quarterly income statement + balance sheet from yfinance.
    Forward-fill to daily so each trading day has the last-known fundamentals.

    Note on look-ahead: yfinance returns report dates, not filing dates.
    Companies typically file 30-60 days after quarter-end, so this slightly
    overstates how quickly data is "known." Conservative strategies should
    add a 45-day lag to the report date.
    """
    t = yf.Ticker(ticker)

    frames = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        for attr, prefix in [
            ("quarterly_income_stmt", "fund_inc"),
            ("quarterly_balance_sheet", "fund_bs"),
        ]:
            raw = getattr(t, attr, None)
            if raw is None or raw.empty:
                continue
            # Transpose → rows=dates, cols=metrics
            df = raw.T.copy()
            df.index = pd.to_datetime(df.index)
            df.columns = [f"{prefix}_{c.lower().replace(' ', '_')[:30]}" for c in df.columns]
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, axis=1).sort_index()

    # Also grab key ratios from .info (point-in-time snapshot — treat as constant)
    info = t.info or {}
    snap_cols = {
        "fund_pe_trailing":  info.get("trailingPE"),
        "fund_pe_forward":   info.get("forwardPE"),
        "fund_price_book":   info.get("priceToBook"),
        "fund_debt_equity":  info.get("debtToEquity"),
        "fund_roe":          info.get("returnOnEquity"),
        "fund_profit_margin":info.get("profitMargins"),
        "fund_beta":         info.get("beta"),
    }
    for col, val in snap_cols.items():
        combined[col] = val   # constant — will forward-fill

    return combined


def _align_fundamentals(fund_df: pd.DataFrame, daily_index: pd.DatetimeIndex) -> pd.DataFrame:
    """Reindex quarterly fundamentals to daily, forward-filling each quarter."""
    if fund_df.empty:
        return pd.DataFrame(index=daily_index)
    combined = fund_df.reindex(daily_index.union(fund_df.index)).sort_index()
    combined = combined.ffill()
    return combined.reindex(daily_index)


# ---------------------------------------------------------------------------
# Macro context  (VIX, 10yr yield, DXY)
# ---------------------------------------------------------------------------

def _load_macro(daily_index: pd.DatetimeIndex) -> pd.DataFrame:
    """Download macro tickers once per session, reindex to match stock dates."""
    global _macro_cache

    rows = {}
    for col, yticker in _MACRO_TICKERS.items():
        if col not in _macro_cache:
            try:
                raw = yf.download(yticker, period="max", auto_adjust=True, progress=False)
                if isinstance(raw.columns, pd.MultiIndex):
                    raw.columns = raw.columns.get_level_values(0)
                _macro_cache[col] = raw["Close"].rename(col)
            except Exception:
                _macro_cache[col] = pd.Series(dtype=float, name=col)
        rows[col] = _macro_cache[col]

    if not rows:
        return pd.DataFrame(index=daily_index)

    macro = pd.DataFrame(rows).reindex(daily_index).ffill()
    return macro


# ---------------------------------------------------------------------------
# News sentiment  (VADER on cached headlines)
# ---------------------------------------------------------------------------

def _load_sentiment(ticker: str, daily_index: pd.DatetimeIndex) -> pd.DataFrame:
    """
    Aggregate VADER sentiment from cached news headlines into daily scores.
    Returns NaN for days with no news coverage.
    Only reads from cache — run news_loader.fetch_edgar() etc. first.
    """
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        from modules.news_loader import _load_cache
    except ImportError:
        return pd.DataFrame(index=daily_index)

    sia = SentimentIntensityAnalyzer()
    frames = []

    for source in ("edgar", "gdelt", "newsapi", "nyt"):
        cached = _load_cache(source, ticker)
        if cached.empty or "headline" not in cached.columns:
            continue
        cached = cached.dropna(subset=["headline"])
        cached["published_at"] = pd.to_datetime(cached["published_at"])
        cached["date"] = cached["published_at"].dt.normalize()
        cached["_score"] = cached["headline"].apply(
            lambda h: sia.polarity_scores(str(h))["compound"]
        )
        frames.append(cached[["date", "_score"]])

    if not frames:
        return pd.DataFrame({"sent_score": np.nan, "sent_count": 0}, index=daily_index)

    all_news = pd.concat(frames, ignore_index=True)
    daily_sent = all_news.groupby("date")["_score"].agg(
        sent_score="mean",
        sent_count="count",
    )
    daily_sent.index = pd.to_datetime(daily_sent.index)
    return daily_sent.reindex(daily_index)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

_ALL_GROUPS = ("ohlcv", "technicals", "fundamentals", "macro", "sentiment")


def load_features(
    ticker: str,
    groups: tuple = _ALL_GROUPS,
    include_holdout: bool = False,
) -> pd.DataFrame:
    """
    Return a wide daily DataFrame combining all requested feature groups.

    groups : subset of ("ohlcv", "technicals", "fundamentals", "macro", "sentiment")
    include_holdout : if True, includes 2024+ data (only for final evaluation)

    Columns are prefixed by group: tech_*, fund_*, macro_*, sent_*
    OHLCV columns (Open, High, Low, Close, Volume) are unprefixed.
    """
    df = load_ohlcv(ticker, include_holdout=include_holdout)

    if "technicals" in groups:
        df = _add_technicals(df)

    if "fundamentals" in groups:
        fund_raw = _load_fundamentals(ticker)
        fund_daily = _align_fundamentals(fund_raw, df.index)
        df = df.join(fund_daily, how="left")

    if "macro" in groups:
        macro = _load_macro(df.index)
        df = df.join(macro, how="left")

    if "sentiment" in groups:
        sent = _load_sentiment(ticker, df.index)
        df = df.join(sent, how="left")

    return df
