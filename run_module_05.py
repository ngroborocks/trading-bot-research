"""
run_module_05.py — intraday technical module (VWAP/RSI/MACD/EMA crossover).

Real backtest needs 1-minute bars (Alpaca). Those are NOT available yet
(no cache, no ALPACA_KEY) -> see HANDOFF Open Blockers B2. This runner:

  1. Tries the real intraday path and reports the blocker clearly.
  2. Runs a CODE SMOKE TEST on daily AAPL bars to prove the indicators +
     strategy integrate with BacktestEngine without error. The daily numbers
     are NOT a day-trading result (VWAP degenerates on daily bars) — they only
     confirm the code runs.
"""

from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.intraday import module_05_intraday_tech as m05


def try_real_intraday():
    print("=== Attempting real intraday backtest (1-minute bars) ===")
    try:
        from modules.intraday_loader import load_intraday
        data = load_intraday("AAPL", "1Min")
        if data.empty:
            print("[blocker] intraday loader returned no data.")
            return
        eng = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
        eng.run(data, m05.make_strategy("AAPL", data), warmup_periods=30)
        print("REAL INTRADAY RESULT:", eng.calculate_metrics())
    except Exception as e:
        msg = str(e).encode("ascii", "replace").decode()   # Windows cp1252-safe
        print(f"[BLOCKER B2] cannot run real intraday backtest -> {type(e).__name__}: {msg}")
        print("  Unblock: add ALPACA_KEY / ALPACA_SECRET to .env, then "
              "load_intraday('AAPL','1Min') will cache minute bars.")


def smoke_test_on_daily():
    print("\n=== CODE SMOKE TEST on DAILY bars (NOT a day-trading result) ===")
    data = load("AAPL")
    eng = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
    eng.run(data, m05.make_strategy("AAPL", data), warmup_periods=30)
    m = eng.calculate_metrics()
    print(f"Smoke test OK - strategy executed through engine. "
          f"trades={m['num_trades']}, sharpe={m['sharpe_ratio']}, maxDD={m['max_drawdown']} "
          f"(daily-bar sanity only; ignore for performance).")


if __name__ == "__main__":
    try_real_intraday()
    smoke_test_on_daily()
