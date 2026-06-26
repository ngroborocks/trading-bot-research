"""
universe_builder.py — pre-registered credit-event-prone universe (W1.3)

PURPOSE
-------
The GE result (module_01a keyword EDGAR cut max drawdown from -85.5% buy&hold
to -57.1%) raises the obvious cherry-pick objection: GE was a famous credit
blow-up, so of course a filing-spike / adverse-keyword detector helped there.

This module fixes the universe BEFORE any backtest is run, selecting names by
EX-ANTE criteria only — sector membership and liquidity — NOT by knowing which
names actually went through distress. The list below is the pre-registration.

PRE-REGISTERED SELECTION CRITERIA (fixed before seeing any results)
-------------------------------------------------------------------
  1. Large-cap US-listed common stock (would-be S&P 500 / large-cap names),
     liquid enough that yfinance and SEC EDGAR both have deep history.
  2. Membership in a sector with a structurally elevated base rate of
     credit events (leverage cycles, commodity shocks, demand collapses,
     restructurings). Sectors chosen on economic priors, NOT outcomes:
        - Financials              (leverage, 2008 exposure)
        - Industrials             (capital-intensive, cyclical)
        - Energy                  (commodity-price driven distress)
        - Transportation          (autos + airlines + cruise: cyclical, COVID)
        - Retail / consumer-cyclical (secular decline, thin margins)
  3. Selection is by SECTOR, not by "did this name have a credit event."
     We deliberately include names that did blow up (GE, AIG, AAL, CCL) AND
     names that largely did not (JPM, CAT, SLB) so the test is not rigged.

This list is FIXED. We do not add/remove tickers after seeing drawdown numbers.
If a ticker fails to fetch (price or EDGAR), it is reported as a failure — it is
NOT silently replaced with a better-behaved name.
"""

# Pre-registered universe: {sector: [tickers]}. Order and membership are frozen.
PREREGISTERED_UNIVERSE = {
    "financials":     ["C", "BAC", "WFC", "AIG", "JPM"],
    "industrials":    ["GE", "BA", "CAT", "MMM"],
    "energy":         ["OXY", "HAL", "SLB", "MRO"],
    "transportation": ["F", "GM", "AAL", "DAL", "UAL", "CCL"],
    "retail":         ["M", "KSS", "GPS"],
}


def all_tickers() -> list:
    """Flat, de-duplicated list of every pre-registered ticker (order preserved)."""
    seen, out = set(), []
    for tickers in PREREGISTERED_UNIVERSE.values():
        for t in tickers:
            if t not in seen:
                seen.add(t)
                out.append(t)
    return out


def sector_of(ticker: str) -> str:
    """Return the pre-registered sector label for a ticker (or 'unknown')."""
    for sector, tickers in PREREGISTERED_UNIVERSE.items():
        if ticker in tickers:
            return sector
    return "unknown"


if __name__ == "__main__":
    tickers = all_tickers()
    print(f"Pre-registered credit-event universe: {len(tickers)} tickers across "
          f"{len(PREREGISTERED_UNIVERSE)} sectors")
    for sector, names in PREREGISTERED_UNIVERSE.items():
        print(f"  {sector:15s}: {', '.join(names)}")
