"""
dashboard.py — print-friendly daily summary of the live paper-trading account.

Shows current paper portfolio value, positions + P&L, today's signals/actions
(from the latest logs/live/*.json), and a reminder of the in-sample expectations
for the traded strategy (Combo 1). Read-only — submits no orders.

    python -m modules.live.dashboard
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

LOG_DIR = Path("logs/live")
INITIAL = 100_000
# Combo 1 equal-weight in-sample expectations (Finding 18 / phase_d.json)
EXPECT = {"Sharpe": 0.36, "Calmar": 0.29, "MaxDD": "-28.5%", "OOS Calmar": 1.33}


def _line(c="-"):
    print(c * 64)


def render():
    load_dotenv(".env", override=True)
    from alpaca.trading.client import TradingClient
    tc = TradingClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"), paper=True)
    acct = tc.get_account()
    positions = tc.get_all_positions()
    equity = float(acct.equity)
    pnl = equity - INITIAL

    _line("=")
    print("  LIVE PAPER TRADING DASHBOARD - Combo 1 (02a-SPY + 01a-GE)")
    _line("=")
    print(f"  Equity:       ${equity:>12,.2f}")
    print(f"  Cash:         ${float(acct.cash):>12,.2f}")
    print(f"  Total P&L:    ${pnl:>+12,.2f}  ({pnl / INITIAL:+.2%} vs $100,000 start)")
    print(f"  Market:       {'OPEN' if tc.get_clock().is_open else 'CLOSED'}")

    _line()
    print("  POSITIONS")
    if positions:
        print(f"    {'sym':<5}{'qty':>8}{'avg_entry':>12}{'current':>10}{'mkt_value':>13}{'unreal_P&L':>13}")
        for p in positions:
            print(f"    {p.symbol:<5}{p.qty:>8}{float(p.avg_entry_price):>12.2f}"
                  f"{float(p.current_price):>10.2f}{float(p.market_value):>13,.0f}"
                  f"{float(p.unrealized_pl):>+13,.0f}")
    else:
        print("    (none - flat, or orders queued until market open)")

    _line()
    logs = sorted(LOG_DIR.glob("*.json"))
    if logs:
        log = json.loads(logs[-1].read_text())
        print(f"  TODAY'S SIGNALS  (run {log['run_at'][:19]}Z, market_open={log['market_open']})")
        for tk, s in log["signals"].items():
            print(f"    {tk} [{s['strategy']}]: {s['action']:<5} weight={s['weight']:.0%} "
                  f"target={s['target_shares']} held={s['held_shares']} delta={s['delta']:+d}")
            print(f"        reason: {s['reasoning']}")
        if log["orders_submitted"]:
            print("  ORDERS SUBMITTED:")
            for o in log["orders_submitted"]:
                print(f"    {o['side']} {o['qty']} {o['ticker']} -> {o['status']}")
        else:
            print("  ORDERS SUBMITTED: none (no rebalance needed)")
    else:
        print("  No live runs logged yet. Run: python -m modules.live.live_runner")

    _line()
    print(f"  IN-SAMPLE EXPECTATION (Combo 1): Sharpe {EXPECT['Sharpe']}, Calmar {EXPECT['Calmar']}, "
          f"MaxDD {EXPECT['MaxDD']}, OOS Calmar {EXPECT['OOS Calmar']}")
    print("  (Forward-test is small-sample; expect high variance until many months accrue.)")
    _line("=")


if __name__ == "__main__":
    render()
