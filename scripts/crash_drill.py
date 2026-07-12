"""
crash_drill.py (T07) - adversarial test of the "never double-trades" claim.

The daily runner claims reconciliation is idempotent toward target, so a crash can't cause a
double-trade. This drill exercises the dangerous window with mocked Alpaca clients (NO real
orders, NO network): the runner submits an order, "crashes" before it fills, and is restarted
while the order is still PENDING (positions not yet updated). A correct executor must NOT submit
a second, duplicate order.

Two cases:
  A. crash BETWEEN computation and submission  -> restart must submit exactly the 1 needed order.
  B. crash AFTER submission, order still pending -> restart must NOT submit a duplicate.

Run from repo root:  venv\\Scripts\\python scripts/crash_drill.py
Exit code 0 = PASS, 1 = FAIL.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.live import alpaca_executor as ax


# ---- minimal mocks matching the shapes alpaca_executor uses ----
class _Acct:
    equity = "100000"; cash = "50000"; buying_power = "100000"


class _Clock:
    is_open = False


class _Pos:
    def __init__(self, symbol, qty, avg=750.0):
        self.symbol = symbol; self.qty = str(qty); self.avg_entry_price = str(avg)
        self.market_value = str(float(qty) * avg); self.unrealized_pl = "0"


class _Quote:
    bid_price = 749.0; ask_price = 751.0


class _OrderResp:
    def __init__(self, i, symbol, side): self.id = i; self.status = "accepted"; self.symbol = symbol; self.side = side


class MockTC:
    """Records submitted orders; open orders persist (simulating an unfilled pending order)."""
    def __init__(self, positions, open_orders=None):
        self._pos = positions
        self._open = list(open_orders or [])
        self.submitted = []

    def get_account(self): return _Acct()
    def get_all_positions(self): return self._pos
    def get_clock(self): return _Clock()

    def submit_order(self, req):
        o = _OrderResp(f"ord{len(self.submitted)+1}", req.symbol, req.side.value)
        self.submitted.append(req)
        self._open.append(o)            # now pending (unfilled)
        return o

    def get_orders(self, filt=None):    # returns currently-open (pending) orders
        return list(self._open)


class MockDC:
    def get_stock_latest_quote(self, req): return {req.symbol_or_symbols: _Quote()}
    def get_stock_latest_trade(self, req): return {req.symbol_or_symbols: type("T", (), {"price": 750.0})()}


def _target_for_57_of_58():
    # held 58 SPY @ ~750; target weight -> 57 shares (a 1-share SELL, like the live book)
    return {"SPY": (57 * 750.0) / 100000.0}


def case_A():
    """Crash BEFORE submission: run1 computes but submits nothing (dry_run stand-in for pre-submit
    crash), run2 restarts and must submit exactly 1."""
    tw = _target_for_57_of_58()
    # run1: compute only, "crash" before any submit
    ax.reconcile(tw, dry_run=True, tc=MockTC([_Pos("SPY", 58)]), dc=MockDC())
    # run2: restart, positions unchanged (nothing filled), real submit
    tc2 = MockTC([_Pos("SPY", 58)])
    ax.reconcile(tw, dry_run=False, tc=tc2, dc=MockDC())
    n = len(tc2.submitted)
    ok = (n == 1)
    print(f"  Case A (crash before submit): restart submitted {n} order(s) -> {'PASS' if ok else 'FAIL'}")
    return ok


def case_B():
    """Crash AFTER submission, order still pending: run1 submits SELL 1 then crashes; run2 restarts
    with the SAME held positions (order unfilled) and must NOT submit a duplicate."""
    tw = _target_for_57_of_58()
    tc = MockTC([_Pos("SPY", 58)])           # shared account: positions NOT updated (pending)
    ax.reconcile(tw, dry_run=False, tc=tc, dc=MockDC())   # run1 submits SELL 1
    after_run1 = len(tc.submitted)
    # "crash" - no fill. run2 restarts against the SAME client (open order still pending).
    ax.reconcile(tw, dry_run=False, tc=tc, dc=MockDC())   # run2 restart
    after_run2 = len(tc.submitted)
    dup = after_run2 - after_run1
    ok = (after_run1 == 1 and dup == 0)
    print(f"  Case B (crash after submit, pending): run1 submitted {after_run1}, "
          f"restart submitted {dup} more -> {'PASS' if ok else 'FAIL (double-trade!)'}")
    return ok


def main():
    print("Crash / double-trade drill (mocked Alpaca - no real orders):")
    a, b = case_A(), case_B()
    ok = a and b
    print(f"\nRESULT: {'PASS - no double-trade in either case' if ok else 'FAIL - see cases above'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
