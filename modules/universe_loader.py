"""
universe_loader.py — S&P 500 constituent universe (Session 13, W1.1).

Provides the current S&P 500 membership for universe-scale experiments.

SURVIVORSHIP-BIAS WARNING (read this before using for backtests)
----------------------------------------------------------------
This loads the *current* (point-in-time = today) S&P 500 membership. Free,
reliable point-in-time historical membership (which names were in the index on
a given past date) is NOT publicly available — it requires a paid/academic
source (CRSP, Compustat, Bloomberg). Backtesting today's constituents over a
past window therefore OVERSTATES returns: it silently conditions on survival
(bankrupt/delisted/demoted names like Lehman, Enron, GE-the-2018-version's
eventual removal, etc. are absent). Any universe-wide performance number built
on this loader MUST be reported with this caveat. For drawdown-reduction
*mechanism* tests (relative, within-name) the bias is milder than for absolute
return claims, but it is never zero.
"""

import io
from pathlib import Path

import pandas as pd
import requests

_WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
_UA = {"User-Agent": "trading-bot-research/1.0 (academic; contact neilgupta999@gmail.com)"}
_OUT = Path("data/universe/sp500_membership.parquet")


def fetch_sp500(save: bool = True) -> pd.DataFrame:
    """Scrape current S&P 500 constituents from Wikipedia.
    Returns DataFrame[ticker, company, sector, sub_industry, date_added, cik].
    yfinance uses '-' not '.' in class tickers (BRK.B -> BRK-B)."""
    resp = requests.get(_WIKI, headers=_UA, timeout=30)
    resp.raise_for_status()
    tbl = pd.read_html(io.StringIO(resp.text), attrs={"id": "constituents"})[0]
    df = pd.DataFrame({
        "ticker": tbl["Symbol"].str.replace(".", "-", regex=False).str.strip(),
        "company": tbl["Security"],
        "sector": tbl["GICS Sector"],
        "sub_industry": tbl["GICS Sub-Industry"],
        "date_added": tbl.get("Date added"),
        "cik": tbl.get("CIK"),
    })
    df["as_of"] = pd.Timestamp.today().normalize()
    df["point_in_time"] = False  # current membership only; NOT historical
    if save:
        _OUT.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(_OUT, index=False)
    return df


def load_universe() -> pd.DataFrame:
    """Load cached membership, fetching if absent."""
    if _OUT.exists():
        return pd.read_parquet(_OUT)
    return fetch_sp500()


def tickers() -> list:
    return load_universe()["ticker"].tolist()


if __name__ == "__main__":
    df = fetch_sp500()
    print(f"S&P 500 membership: {len(df)} names, {df['sector'].nunique()} sectors -> {_OUT}")
    print(df["sector"].value_counts().to_string())
