"""
signal_today.py — "given today, here's what to do" CLI (runtime/inference mode).

Reuses the EXISTING backtest module code to read today's signal as-of the latest
cached daily bar. Output: action (BUY / HOLD-LONG / SELL / STAY-FLAT) + reasoning
+ a heuristic confidence + a suggested position size at $100k capital.

    python -m modules.runtime.signal_today --ticker GE --strategy 01a
    python -m modules.runtime.signal_today --ticker SPY --strategy 02a
    python -m modules.runtime.signal_today --portfolio combo1

Strategies: 01a (keyword EDGAR risk-off) | 02a (12-1 momentum).
Paper/advisory only — this prints guidance, it does not trade (see modules.live).
"""

import argparse

import pandas as pd

from modules.data_loader import load
from modules.live.live_runner import todays_signal, COMBO, CAP


def _confidence(ticker, strat_name, exposure):
    """Heuristic confidence in [0,1] from signal strength (documented as heuristic)."""
    data = load(ticker, include_holdout=True)
    c = data["Close"]
    if strat_name == "02a":
        mom = float(c.iloc[-21] / c.iloc[-252] - 1) if len(c) > 252 else 0.0
        return round(min(1.0, abs(mom) / 0.30), 2)          # |12-1 momentum| / 30%
    if strat_name == "01a":
        # active risk-off exit is a higher-conviction call than default-invested
        return 0.70 if exposure == 0 else 0.50
    return 0.5


def _action(exposure):
    return ("LONG", "BUY / hold long") if exposure else ("FLAT", "SELL / stay in cash")


def _one(ticker, strat_name, weight=1.0):
    sig = todays_signal(ticker, strat_name)
    state, action = _action(sig["exposure"])
    conf = _confidence(ticker, strat_name, sig["exposure"])
    target_value = CAP * 0.95 * weight * sig["exposure"]
    return {**sig, "state": state, "action": action, "confidence": conf,
            "suggested_value": round(target_value, 2), "weight": weight}


def _print(s):
    print(f"  {s['ticker']} [{s['strategy']}]  ->  {s['action'].upper()}")
    print(f"     signal as-of : {s['signal_date']}")
    print(f"     confidence   : {s['confidence']:.0%} (heuristic)")
    print(f"     position size: ${s['suggested_value']:,.0f}"
          + (f"  ({s['weight']:.0%} of $100k sleeve)" if s['weight'] != 1.0 else "  (95% of $100k)"))
    print(f"     reasoning    : {s['reasoning']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker")
    ap.add_argument("--strategy", choices=["01a", "02a"])
    ap.add_argument("--portfolio", choices=["combo1"])
    a = ap.parse_args()

    print("=" * 60)
    print("  SIGNAL TODAY (advisory; as-of latest cached bar)")
    print("=" * 60)
    if a.portfolio == "combo1":
        print("  Portfolio: Combo 1 (equal-weight 02a-SPY + 01a-GE)\n")
        for ticker, strat_name, weight in COMBO:
            _print(_one(ticker, strat_name, weight))
            print()
    elif a.ticker and a.strategy:
        _print(_one(a.ticker.upper(), a.strategy))
    else:
        ap.error("provide --ticker T --strategy {01a,02a}  OR  --portfolio combo1")
    print("=" * 60)


if __name__ == "__main__":
    main()
