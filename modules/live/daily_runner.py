"""
daily_runner.py — live daily trader for the champion stack / Combo 1 on Alpaca PAPER (W5.1).

Once per market day it: (1) computes today's target instrument weights for the chosen book,
(2) reconciles Alpaca paper positions to them via alpaca_executor (smart routing), and
(3) logs + prints a summary of every decision. Crash-safe: any failure is caught, logged,
and the run aborts cleanly (reconciliation is idempotent toward the target, so the next run
trues-up — never double-trades).

  venv\\Scripts\\python -m modules.live.daily_runner [--book champion|combo1]
                                                     [--dry-run]
                                                     [--order-type marketable_limit|market]

Book mapping (sleeve LONG/FLAT signals come from the EXISTING strategy code via live_runner):
  - champion : champion stack v9 — instrument weight = vol_target_expo x sum over the stack's
               sleeves on that instrument of (sleeve DD-overlay weight x sleeve LONG/FLAT).
               SPY = expo*(W[02a_SPY]*sig + W[buyhold_SPY]); GE = expo*W[01a_GE]*sig;
               AAPL = expo*W[01a_AAPL]*sig.   (matches the backtest mechanic)
  - combo1   : 50% 02a-SPY + 50% 01a-GE (the existing live_runner book).

HONESTY NOTE (S14 F72): default book = champion (LOWEST OOS drawdown -18.3%) but it had the
LOWEST OOS return/Sharpe (0.76 < Combo1 1.05 < 1/N 0.99). Use --book combo1 for the
best-OOS-return book. Signals are as-of the latest cached daily bar — refresh caches
(data_loader / news_loader.fetch_edgar) before the run for the freshest signals.

PAPER ONLY — never real money.
"""
import argparse
import json
import traceback
from datetime import datetime, timezone
from pathlib import Path

from modules.live.live_runner import todays_signal
from modules.live import alpaca_executor as ax
from modules.live.notifier import notify
from modules.agents.capital_manager_champions import (
    champion_stack_weights, CHAMPION_SLEEVES, DD_X, VOL_TARGET,
)

LOG_DIR = Path("logs/live")


def champion_targets():
    W, expo, asof = champion_stack_weights(allow_holdout=True)
    e_spy = todays_signal("SPY", "02a")
    e_ge = todays_signal("GE", "01a")
    e_aapl = todays_signal("AAPL", "01a")
    targets = {
        "SPY": expo * (W["02a_SPY"] * e_spy["exposure"] + W["buyhold_SPY"]),
        "GE":  expo * (W["01a_GE"] * e_ge["exposure"]),
        "AAPL": expo * (W["01a_AAPL"] * e_aapl["exposure"]),
    }
    detail = {
        "asof": str(asof.date()),
        "vol_target_exposure": round(expo, 4),
        "sleeve_weights": {k: round(float(W[k]), 4) for k in CHAMPION_SLEEVES},
        "sleeve_signals": {"02a_SPY": e_spy, "01a_GE": e_ge, "01a_AAPL": e_aapl},
        "params": {"dd_x": DD_X, "vol_target": VOL_TARGET},
    }
    return {k: round(float(v), 4) for k, v in targets.items()}, detail


def combo1_targets():
    e_spy = todays_signal("SPY", "02a")
    e_ge = todays_signal("GE", "01a")
    targets = {"SPY": round(0.5 * e_spy["exposure"], 4), "GE": round(0.5 * e_ge["exposure"], 4)}
    detail = {"sleeve_signals": {"02a_SPY": e_spy, "01a_GE": e_ge}}
    return targets, detail


def run(book="champion", dry_run=True, order_type="marketable_limit", stop_loss_pct=None):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"daily_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
    try:
        targets, detail = champion_targets() if book == "champion" else combo1_targets()
        result = ax.reconcile(targets, dry_run=dry_run, order_type=order_type, stop_loss_pct=stop_loss_pct)
        record = {
            "run_at": datetime.now(timezone.utc).isoformat(), "book": book, "dry_run": dry_run,
            "order_type": order_type, "clock_open": result["clock_open"],
            "target_weights": targets, "detail": detail, "account": result["account"],
            "plan": result["plan"], "orders_submitted": result["orders"], "status": "ok",
        }
    except Exception as e:
        record = {"run_at": datetime.now(timezone.utc).isoformat(), "book": book,
                  "dry_run": dry_run, "status": "error", "error": str(e),
                  "traceback": traceback.format_exc()}
    log_path.write_text(json.dumps(record, indent=2, default=str))
    print(notify(record))
    print(f"  log -> {log_path}")
    return record


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", choices=["champion", "combo1"], default="champion")
    ap.add_argument("--dry-run", action="store_true", help="compute targets, submit NO orders")
    ap.add_argument("--order-type", choices=["marketable_limit", "market"], default="marketable_limit")
    ap.add_argument("--stop-loss-pct", type=float, default=None,
                    help="optional: flatten a held name down more than this fraction (off by default)")
    a = ap.parse_args()
    run(book=a.book, dry_run=a.dry_run, order_type=a.order_type, stop_loss_pct=a.stop_loss_pct)
