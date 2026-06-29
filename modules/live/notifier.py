"""
notifier.py — human-readable daily summary of a daily_runner record (W5.3).

Reports what was traded and why. Channels: console + the JSON log (always); an optional
Slack/email webhook is a documented stub — set NOTIFY_WEBHOOK in .env to POST the summary.
"""
import json
import os
import urllib.request


def summarize(rec):
    if rec.get("status") == "error":
        return (f"[daily_runner] ERROR (book={rec.get('book')}): {rec.get('error')}\n"
                f"  run aborted + logged; reconciliation is idempotent so the next run trues-up "
                f"(no double-trade).")
    acct = rec["account"]
    lines = [f"[daily_runner] book={rec['book']} dry_run={rec['dry_run']} "
             f"market_open={rec.get('account') and rec.get('clock_open')} "
             f"equity=${acct['equity']:,.0f} cash=${acct['cash']:,.0f}"]
    for p in rec["plan"]:
        lines.append(f"  {p['ticker']:5s} target_w={p['target_weight']:>6.1%} @${p['price']:>8.2f}  "
                     f"target={p['target_shares']:>5d} held={p['held_shares']:>5d} delta={p['delta']:>+5d}")
    for nm, s in rec.get("detail", {}).get("sleeve_signals", {}).items():
        lines.append(f"    [{nm}] {s['action']}: {s['reasoning']}")
    if "vol_target_exposure" in rec.get("detail", {}):
        d = rec["detail"]
        lines.append(f"    vol-target exposure={d['vol_target_exposure']:.0%}  "
                     f"sleeve_w={d['sleeve_weights']}")
    lines.append(f"  orders submitted: {len(rec['orders_submitted'])}")
    pos = acct.get("positions", {})
    if pos:
        upl = sum(v["unrealized_pl"] for v in pos.values())
        lines.append(f"  open positions: {len(pos)}  unrealized P&L=${upl:,.0f}")
    return "\n".join(lines)


def notify(rec):
    msg = summarize(rec)
    hook = os.getenv("NOTIFY_WEBHOOK")
    if hook:
        try:
            urllib.request.urlopen(hook, data=json.dumps({"text": msg}).encode(), timeout=10)
        except Exception:
            pass  # console + log are the source of truth; webhook is best-effort
    return msg
