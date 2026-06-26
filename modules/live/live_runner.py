"""
live_runner.py — forward-test the best strategy on an Alpaca PAPER account.

Runs once per market day (cron-able). It trades **Combo 1** (the study's best
strategy: 50% momentum on SPY via module_02a + 50% EDGAR risk-off on GE via
module_01a), and also LOGS the standalone 01a/02a signals for reference.

Pipeline (reuses the EXISTING backtest module code — no signal logic re-implemented):
  1. For each sleeve, build the strategy on the full cached daily history and read
     today's target position from the last bar -> exposure (LONG=1 / FLAT=0).
  2. Size to the live paper equity (50% per sleeve when LONG, else cash).
  3. Compare to current Alpaca positions; submit market orders for the delta.
  4. Log every decision + order + account snapshot to logs/live/<date>.json.

Data note: uses the latest *cached* daily bars (through the last fetch). For a
true daily run, refresh the caches first (news_loader.fetch_edgar / data_loader);
the signal is as-of the latest cached bar, stamped in the log.

PAPER TRADING ONLY — never real money. Use --dry-run to compute signals without
submitting orders.
"""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from modules.data_loader import load
from modules.news_loader import _load_cache
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a

CAP = 100_000
# (ticker, strategy_name, portfolio weight) — Combo 1 equal-weight
COMBO = [("SPY", "02a", 0.5), ("GE", "01a", 0.5)]
LOG_DIR = Path("logs/live")


def _build(ticker, strat_name, data):
    if strat_name == "02a":
        return m02a.make_strategy(ticker, data, initial_capital=CAP)
    if strat_name == "01a":
        return m01a.make_strategy(ticker, data, initial_capital=CAP)
    raise ValueError(strat_name)


def _reasoning(ticker, strat_name, data, exposure):
    c = data["Close"]
    if strat_name == "02a":
        mom = float(c.iloc[-21] / c.iloc[-252] - 1) if len(c) > 252 else 0.0
        return f"12-1 momentum = {mom:+.1%} -> {'LONG' if exposure else 'FLAT (downtrend)'}"
    if strat_name == "01a":
        f = _load_cache("edgar", ticker)
        n = 0
        if not f.empty:
            pa = pd.to_datetime(f["published_at"]); last = data.index[-1]
            n = int(((pa < last) & (pa >= last - pd.Timedelta(days=90))).sum())
        return (f"EDGAR: {n} 8-K filings in trailing 90d; "
                f"{'INVESTED (no distress signal)' if exposure else 'RISK-OFF (bearish composite/spike)'}")
    return ""


def todays_signal(ticker, strat_name):
    data = load(ticker, include_holdout=True)
    strat = _build(ticker, strat_name, data)
    target = strat(data, len(data) - 1)          # backtest-scaled shares for the last bar
    exposure = 1.0 if target and target > 0 else 0.0
    return {
        "ticker": ticker, "strategy": strat_name,
        "signal_date": str(data.index[-1].date()),
        "exposure": exposure,
        "action": "LONG" if exposure else "FLAT",
        "reasoning": _reasoning(ticker, strat_name, data, exposure),
    }


def _latest_price(dc, ticker):
    from alpaca.data.requests import StockLatestTradeRequest
    t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=ticker))
    return float(t[ticker].price)


def run(dry_run=False):
    load_dotenv(".env", override=True)
    from alpaca.trading.client import TradingClient
    from alpaca.trading.requests import MarketOrderRequest
    from alpaca.trading.enums import OrderSide, TimeInForce
    from alpaca.data.historical import StockHistoricalDataClient

    tc = TradingClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"), paper=True)
    dc = StockHistoricalDataClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"))

    acct = tc.get_account()
    equity = float(acct.equity)
    positions = {p.symbol: float(p.qty) for p in tc.get_all_positions()}
    clock = tc.get_clock()

    signals, plan, orders = {}, [], []
    for ticker, strat_name, weight in COMBO:
        sig = todays_signal(ticker, strat_name)
        price = _latest_price(dc, ticker)
        target_shares = int((equity * weight * sig["exposure"]) / price)
        held = int(positions.get(ticker, 0))
        delta = target_shares - held
        sig.update({"price": round(price, 2), "weight": weight,
                    "target_shares": target_shares, "held_shares": held, "delta": delta})
        signals[ticker] = sig
        plan.append((ticker, delta))
        if delta != 0 and not dry_run:
            side = OrderSide.BUY if delta > 0 else OrderSide.SELL
            o = tc.submit_order(MarketOrderRequest(symbol=ticker, qty=abs(delta),
                                                   side=side, time_in_force=TimeInForce.DAY))
            orders.append({"ticker": ticker, "side": side.value, "qty": abs(delta),
                           "order_id": str(o.id), "status": str(o.status)})

    # standalone reference signals (logged, not traded)
    ref = {"01a_GE": todays_signal("GE", "01a"), "02a_SPY": todays_signal("SPY", "02a")}

    record = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "market_open": bool(clock.is_open),
        "dry_run": dry_run,
        "account": {"equity": equity, "cash": float(acct.cash), "buying_power": float(acct.buying_power)},
        "traded_strategy": "Combo 1 (50% 02a-SPY + 50% 01a-GE)",
        "signals": signals,
        "reference_signals": ref,
        "orders_submitted": orders,
    }
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
    log_path.write_text(json.dumps(record, indent=2, default=str))

    print(f"[live_runner] equity=${equity:,.0f} market_open={clock.is_open} dry_run={dry_run}")
    for tk, s in signals.items():
        print(f"  {tk} {s['strategy']}: {s['action']} target={s['target_shares']} held={s['held_shares']} "
              f"delta={s['delta']}  ({s['reasoning']})")
    print(f"  orders submitted: {len(orders)}")
    print(f"  log -> {log_path}")
    return record


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="compute signals, submit NO orders")
    a = ap.parse_args()
    run(dry_run=a.dry_run)
