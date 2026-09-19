"""
module_01a_edgar_algo.py — Algorithmic EDGAR 8-K signal (baseline, no ML)

Two signals combined into a composite score at each trading day:

  1. Filing frequency spike
     Count 8-Ks in trailing 30 calendar days. Compare to the ticker's own
     expanding historical baseline (mean + std computed from all past windows,
     shifted by 1 day so today's count never inflates its own baseline).
     Spike (z-score > threshold) = bearish (-1).

  2. Keyword sentiment
     Scan full text of recent filings for positive/negative financial language.
     Net score in [-1, +1].

Composite = keyword_signal + frequency_signal
  > +0.1  → long (position_shares)
  < -0.1  → flat (0)
  else    → neutral_position (two-state rule; the half-position middle band is not implemented)

Usage:
    from modules.strategies.long_term.module_01a_edgar_algo import make_strategy
    from modules.backtest_engine import BacktestEngine
    from modules.data_loader import load
    from modules.news_loader import fetch_edgar

    fetch_edgar("AAPL")                    # one-time cache population (~3 min)
    data = load("AAPL")
    engine = BacktestEngine()
    engine.run(data, make_strategy("AAPL", data, initial_capital=100_000), warmup_periods=30)
    print(engine.calculate_metrics())
"""

import html as _html

import numpy as np
import pandas as pd
from modules.news_loader import _load_cache

# ---------------------------------------------------------------------------
# Keyword lists — tuned for SEC 8-K filing language, not press releases.
# ---------------------------------------------------------------------------

# Signals real adverse events that appear verbatim in 8-K filings.
_BEARISH = [
    "restatement", "material weakness", "going concern", "bankruptcy",
    "restructuring", "sec investigation", "subpoena", "fraud", "default",
    "delisted", "impairment", "write-down", "write-off", "recall",
    "class action", "whistleblower", "criminal", "indictment",
    "cease and desist", "goodwill impairment", "asset impairment",
    "regulatory action", "consent order", "securities violation",
    "terminated", "resignation of", "departure of",
]

# 8-K filings announce events (M&A, buybacks, dividends) not analyst language.
# "record revenue" / "beat estimates" live in EX-99.1 exhibits, not here.
_BULLISH = [
    "share repurchase program", "stock repurchase program",
    "repurchase up to", "authorized to repurchase",
    "cash dividend", "quarterly dividend", "special dividend",
    "definitive agreement", "entered into an agreement",
    "completed the acquisition", "closed the acquisition",
    "strategic acquisition", "acquired all",
    "exclusive license", "licensing agreement",
    "new product", "product launch",
    "appointed", "elected to the board",
]


def _keyword_score(text: str) -> float:
    """Net keyword score for one filing. Returns float in [-1, 1]."""
    if not text:
        return 0.0
    # Decode HTML entities (&nbsp; &amp; etc.) before matching
    t = _html.unescape(text).lower()
    bearish = sum(1 for kw in _BEARISH if kw in t)
    bullish = sum(1 for kw in _BULLISH if kw in t)
    total = bearish + bullish
    return 0.0 if total == 0 else (bullish - bearish) / total


# ---------------------------------------------------------------------------
# Signal pre-computation (runs once before the backtest loop)
# ---------------------------------------------------------------------------

def _build_signal_table(
    filings: pd.DataFrame,
    trading_index: pd.DatetimeIndex,
    lookback_days: int,
    spike_threshold: float,
) -> pd.DataFrame:
    """
    Pre-compute composite signal for every date in trading_index.

    No look-ahead: at each date D, only filings with published_at < D are used.
    The frequency baseline uses an expanding window shifted by 1 period so
    today's count is never included in its own baseline.

    Returns DataFrame indexed by trading_index with columns:
        kw_signal    — mean keyword score of recent filings, in [-1, 1]
        freq_signal  — 0 normally, -1 on a filing spike
        composite    — kw_signal + freq_signal
    """
    if filings.empty:
        return pd.DataFrame(
            {"kw_signal": 0.0, "freq_signal": 0.0, "composite": 0.0},
            index=trading_index,
        )

    filings = filings.copy()
    filings["published_at"] = pd.to_datetime(filings["published_at"])
    filings["kw_score"] = filings["full_text"].fillna("").apply(_keyword_score)
    filings = filings.sort_values("published_at")

    counts, kw_scores = [], []
    for date in trading_index:
        window_start = date - pd.Timedelta(days=lookback_days)
        mask = (filings["published_at"] < date) & (filings["published_at"] >= window_start)
        recent = filings[mask]
        counts.append(len(recent))
        kw_scores.append(float(recent["kw_score"].mean()) if not recent.empty else 0.0)

    sig = pd.DataFrame({"count": counts, "kw_signal": kw_scores}, index=trading_index)

    # Expanding baseline — shift(1) so each day's baseline excludes itself
    shifted = sig["count"].shift(1)
    base_mean = shifted.expanding().mean().fillna(0)
    base_std  = shifted.expanding().std().fillna(1).replace(0, 1)

    z = (sig["count"] - base_mean) / base_std
    sig["freq_signal"] = np.where(z > spike_threshold, -1.0, 0.0)
    sig["composite"]   = sig["kw_signal"] + sig["freq_signal"]

    return sig[["kw_signal", "freq_signal", "composite"]]


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def make_strategy(
    ticker: str,
    data: pd.DataFrame,
    lookback_days: int = 30,
    spike_threshold: float = 1.5,
    initial_capital: float = 100_000.0,
    capital_fraction: float = 0.95,
    neutral_fraction: float = 1.0,
):
    """
    Build and return a strategy function ready for BacktestEngine.run().

    Signals are pre-computed for every date in data.index before the backtest
    loop starts — strategy function itself is O(1) per bar.

    ticker           : must have EDGAR cache (run fetch_edgar(ticker) first)
    data             : the same OHLCV DataFrame you will pass to engine.run()
    lookback_days    : trailing calendar-day window for filing signals
    spike_threshold  : z-score above which filing count is called a spike
    initial_capital  : match what you pass to BacktestEngine (default 100_000)
    capital_fraction : fraction of capital deployed when fully invested
    neutral_fraction : fraction of full_position held when signal is neutral.
                       1.0 (default) = fully invested by default, EDGAR only
                       triggers risk-off exits. 0.5 = half position by default.

    Signal logic:
        composite < -0.1  → 0 shares            (bearish: exit)
        composite >= -0.1 → neutral_position    (neutral/bullish: hold default)
    """
    filings = _load_cache("edgar", ticker)
    if filings.empty:
        print(f"[module_01a] WARNING: no EDGAR cache for {ticker}. "
              f"Run fetch_edgar('{ticker}') first. Strategy will return 0.")

    signals = _build_signal_table(filings, data.index, lookback_days, spike_threshold)

    first_price = float(data["Close"].iloc[0])
    full_position    = max(1, int(initial_capital * capital_fraction / first_price))
    neutral_position = max(1, int(full_position * neutral_fraction))

    def strategy(history: pd.DataFrame, idx: int) -> int:
        date = history.index[-1]
        composite = float(signals.loc[date, "composite"]) if date in signals.index else 0.0
        return 0 if composite < -0.1 else neutral_position

    return strategy
