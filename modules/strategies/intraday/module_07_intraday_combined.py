"""
module_07_intraday_combined.py — intraday technicals (05) gated by news (06).

Long only when the module_05 technical signal AND the module_06 news overlay both
say long; flat otherwise. The news filter is intended to suppress some of
module_05's overtrading (only trade technicals when news isn't negative).

AAPL-only (inherits module_06's AAPL-only news constraint).
"""

from modules.strategies.intraday import module_05_intraday_tech as m05
from modules.strategies.intraday import module_06_intraday_news as m06


def make_strategy(ticker, data, initial_capital=100_000.0, capital_fraction=0.95):
    tech = m05.make_strategy(ticker, data, initial_capital, capital_fraction)
    news = m06.make_strategy(ticker, data, initial_capital, capital_fraction)

    def strategy(history, idx):
        # both sleeves use the same full-position size -> min() = AND (0 or full)
        return min(tech(history, idx), news(history, idx))

    return strategy
