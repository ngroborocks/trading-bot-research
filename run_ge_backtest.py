import sys
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv('.env')

import pandas as pd
from modules.data_loader import load
from modules.news_loader import fetch_edgar
from modules.backtest_engine import BacktestEngine
from modules.strategies.long_term.module_01a_edgar_algo import make_strategy

TICKER = "GE"
INITIAL_CAPITAL = 100_000

print(f"\n=== {TICKER} Backtest: EDGAR Signal vs Buy-and-Hold ===\n")

# Fetch EDGAR data
print("Fetching EDGAR data...")
edgar_df = fetch_edgar(TICKER)
print(f"Total 8-Ks: {len(edgar_df):,}")

# Load price data
print("Loading price data...")
data = load(TICKER)
print(f"OHLCV: {len(data):,} bars ({data.index[0].date()} to {data.index[-1].date()})")

# Buy-and-hold baseline
bh_shares = max(1, int(INITIAL_CAPITAL * 0.95 / float(data["Close"].iloc[0])))
def buy_and_hold(history, idx):
    return bh_shares

engine_bh = BacktestEngine()
engine_bh.run(data, buy_and_hold)
metrics_bh = engine_bh.calculate_metrics()

print(f"\nBuy-and-Hold: {bh_shares:,} shares at ${float(data['Close'].iloc[0]):.2f}")

# EDGAR strategy
print(f"\nRunning EDGAR Algo strategy...")
edgar_strategy = make_strategy(TICKER, data, initial_capital=INITIAL_CAPITAL)
engine_edgar = BacktestEngine()
engine_edgar.run(data, edgar_strategy, warmup_periods=30)
metrics_edgar = engine_edgar.calculate_metrics()

# Results table
print(f"\n{'Metric':<22} {'Buy & Hold':>14} {'EDGAR Algo':>14} {'Difference':>14}")
print("-" * 65)
for k in ["total_return", "annualised_return", "sharpe_ratio", "max_drawdown", "calmar_ratio", "win_rate", "num_trades"]:
    bh = metrics_bh.get(k, "n/a")
    ed = metrics_edgar.get(k, "n/a")

    if k in ("total_return", "annualised_return", "max_drawdown"):
        fmt = ".1%"
        if isinstance(bh, float) and isinstance(ed, float):
            diff = ed - bh
            diff_str = f"{diff:+.1%}"
        else:
            diff_str = ""
    elif isinstance(bh, float):
        fmt = ".2f"
        if isinstance(bh, float) and isinstance(ed, float):
            diff = ed - bh
            diff_str = f"{diff:+.2f}"
        else:
            diff_str = ""
    else:
        fmt = ""
        diff_str = ""

    bh_str = f"{bh:{fmt}}" if fmt else str(bh)
    ed_str = f"{ed:{fmt}}" if fmt else str(ed)
    print(f"{k:<22} {bh_str:>14} {ed_str:>14} {diff_str:>14}")

# Equity curves
bh_eq    = pd.Series(engine_bh.equity_series().values,    index=data.index)
edgar_eq = pd.Series(engine_edgar.equity_series().values, index=data.index)

# Find the 2018-2019 collapse period (2018-01-01 is a holiday: use the first trading day on/after it)
collapse_start = bh_eq.index[bh_eq.index.searchsorted(pd.Timestamp('2018-01-01'))]
collapse_end   = pd.Timestamp('2019-12-31')
if collapse_start in bh_eq.index and collapse_end in bh_eq.index:
    bh_collapse   = (bh_eq.loc[collapse_end] - bh_eq.loc[collapse_start]) / bh_eq.loc[collapse_start]
    edgar_collapse = (edgar_eq.loc[collapse_end] - edgar_eq.loc[collapse_start]) / edgar_eq.loc[collapse_start]
    print(f"\n2018-2019 Collapse Period:")
    print(f"  Buy-and-Hold return: {bh_collapse:+.1%}")
    print(f"  EDGAR Algo return:   {edgar_collapse:+.1%}")
    print(f"  Outperformance:      {edgar_collapse - bh_collapse:+.1%}")

print(f"\nDone!")
