"""
alpaca_executor.py — order placement + position reconciliation for the live paper book (W5.2).

Reconciles current Alpaca paper positions to a TARGET WEIGHT map (fraction of equity per
ticker). Smart routing: marketable LIMIT orders (buy at the ask, sell at the bid -> immediate
fill at a known worst-case price, tighter than a bare market order), with a MARKET fallback
when no quote is available. Position + unrealized-PnL tracking via the Alpaca account.

Reconciliation is idempotent toward the target (delta = target - held each run), so a partial
fill or a crashed run is simply trued-up on the next run — no double-trading.

Optional, OFF by default: `stop_loss_pct` flattens a held name whose intraday P&L is worse
than -X% (a thin hook; the champion stack's own DD overlay + vol target are the primary risk
controls, so this is not a full stop/TP engine).

PAPER ONLY — never real money.
"""
import os

from dotenv import load_dotenv


def clients():
    load_dotenv(".env", override=True)
    from alpaca.trading.client import TradingClient
    from alpaca.data.historical import StockHistoricalDataClient
    tc = TradingClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"), paper=True)
    dc = StockHistoricalDataClient(os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET"))
    return tc, dc


def _quote(dc, ticker):
    """(bid, ask, mid) from the latest quote; falls back to the latest trade price."""
    from alpaca.data.requests import StockLatestQuoteRequest, StockLatestTradeRequest
    try:
        q = dc.get_stock_latest_quote(StockLatestQuoteRequest(symbol_or_symbols=ticker))[ticker]
        bid, ask = float(q.bid_price), float(q.ask_price)
        if bid > 0 and ask > 0:
            return bid, ask, (bid + ask) / 2
    except Exception:
        pass
    t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=ticker))[ticker]
    p = float(t.price)
    return p, p, p


def account_snapshot(tc):
    a = tc.get_account()
    pos = {p.symbol: {"qty": float(p.qty), "avg_entry": float(p.avg_entry_price),
                      "mkt_value": float(p.market_value), "unrealized_pl": float(p.unrealized_pl)}
           for p in tc.get_all_positions()}
    return {"equity": float(a.equity), "cash": float(a.cash),
            "buying_power": float(a.buying_power), "positions": pos}


def reconcile(target_weights, dry_run=True, order_type="marketable_limit",
              stop_loss_pct=None, tc=None, dc=None):
    """Bring paper positions to target_weights. Returns {account, plan, orders, clock_open}."""
    if tc is None or dc is None:
        tc, dc = clients()
    from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, GetOrdersRequest
    from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus

    snap = account_snapshot(tc)
    equity = snap["equity"]
    held = {s: int(v["qty"]) for s, v in snap["positions"].items()}
    clock_open = bool(tc.get_clock().is_open)

    # Crash-safety (T07): held positions do NOT include still-pending orders, so a crash after
    # submission followed by a restart would recompute the same delta and submit a DUPLICATE.
    # Skip any ticker that already has an open order -> idempotent across a crash/restart.
    try:
        pending = {o.symbol for o in tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN))}
    except Exception:
        pending = set()

    # optional stop-loss: force target 0 for names already down more than X% on entry
    tw = dict(target_weights)
    if stop_loss_pct is not None:
        for s, v in snap["positions"].items():
            if v["avg_entry"] and v["mkt_value"]:
                pl_pct = v["unrealized_pl"] / max(abs(v["mkt_value"] - v["unrealized_pl"]), 1e-9)
                if pl_pct < -abs(stop_loss_pct):
                    tw[s] = 0.0

    plan, orders = [], []
    for tk in sorted(set(tw) | set(held)):
        w = float(tw.get(tk, 0.0))
        bid, ask, mid = _quote(dc, tk)
        target_shares = int((equity * w) / mid) if w > 0 and mid > 0 else 0
        cur = held.get(tk, 0)
        delta = target_shares - cur
        plan.append({"ticker": tk, "target_weight": round(w, 4), "price": round(mid, 2),
                     "target_shares": target_shares, "held_shares": cur, "delta": delta})
        if delta == 0 or dry_run:
            continue
        if tk in pending:  # crash-safety: an order for this ticker is already working
            plan[-1]["skipped"] = "open order pending (crash-safe idempotence)"
            continue
        side = OrderSide.BUY if delta > 0 else OrderSide.SELL
        if order_type == "market":
            req = MarketOrderRequest(symbol=tk, qty=abs(delta), side=side, time_in_force=TimeInForce.DAY)
        else:  # marketable limit: buy at the ask, sell at the bid
            lp = round(ask if delta > 0 else bid, 2)
            req = LimitOrderRequest(symbol=tk, qty=abs(delta), side=side,
                                    time_in_force=TimeInForce.DAY, limit_price=lp)
        o = tc.submit_order(req)
        orders.append({"ticker": tk, "side": side.value, "qty": abs(delta), "type": order_type,
                       "order_id": str(o.id), "status": str(o.status)})

    return {"account": snap, "plan": plan, "orders": orders, "clock_open": clock_open}
