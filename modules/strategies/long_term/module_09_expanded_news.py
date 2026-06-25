"""
module_09_expanded_news.py — expanded long-term multi-source news sentiment.

module_03 used EDGAR + GDELT + NYT. module_09 adds the Benzinga source (via the
Alpaca News API, 2020-2023, second-level timestamps) for a 4-source FinBERT
sentiment signal.

On the requested Reuters / Bloomberg / WSJ expansion: their *direct* historical
feeds are paywalled (WSJ) or RSS-recent-only (Reuters/Bloomberg give only the
latest ~50 items, no 2020-2023 archive). However those outlets are already
aggregated in our data: GDELT indexes reuters.com / bloomberg.com / wsj.com
globally, and Benzinga reprints wire content. So module_09's GDELT + Benzinga
sources DO carry Reuters/Bloomberg/WSJ coverage — just not as separable feeds.

Thin wrapper over module_03 (same FinBERT scoring + signal logic) with the
expanded source list, so the comparison to module_03 is exact.
"""

from modules.strategies.long_term import module_03_multisource_news as m03

EXPANDED_SOURCES = ("edgar", "gdelt", "nyt", "benzinga")


def make_strategy(ticker, data, sources=EXPANDED_SOURCES, lookback_days=30,
                  initial_capital=100_000.0, capital_fraction=0.95, neutral_fraction=1.0):
    return m03.make_strategy(ticker, data, sources=sources, lookback_days=lookback_days,
                             initial_capital=initial_capital, capital_fraction=capital_fraction,
                             neutral_fraction=neutral_fraction)
