"""
capital_manager.py — unified meta-allocator across strategies (Session 12, W6).

Allocates capital across a set of strategy "sleeves" (each a daily return stream)
with confidence x recent-accuracy x diversity weighting, self-adjusting monthly,
under risk overlays (per-sleeve concentration cap + portfolio drawdown de-risking).
Two modes:
  - mechanical : trailing-window stats -> weights (fast, full history)
  - claude     : claude-sonnet-4-6 sees the trailing stats table and outputs
                 weights + chain-of-thought reasoning (bounded # of rebalances)

HONESTY / scope: the usable signal universe is the DAILY strategies that produce
return streams (01a/02a/04/03/09). The intraday modules (05/07/10/19-23) are
transaction-cost losers and the alt-data/social modules (11-18, 29-31) are
blocked or null, so they carry no usable historical signal and are excluded as
inputs (documented in Finding 51). No look-ahead: weights at month t use only
returns < t and are applied shifted.
"""

import json
import os
import numpy as np
import pandas as pd

RF = 0.04
LOOKBACK = 63          # trailing window for confidence/accuracy/correlation (~quarter)
MAX_WEIGHT = 0.40      # per-sleeve concentration cap
DD_CAP = 0.15          # portfolio drawdown beyond which exposure is halved
DD_DERISK = 0.5


def _trailing_sharpe(r):
    e = r - RF / 252
    return float(e.mean() / e.std() * np.sqrt(252)) if e.std() > 0 else 0.0


def mechanical_weights(window: pd.DataFrame):
    """window = trailing returns (rows=days, cols=sleeves), strictly before the rebalance.
    Returns a weight Series (sums to <=1). confidence x accuracy x diversity, capped."""
    cols = window.columns
    sharpe = {c: max(0.0, _trailing_sharpe(window[c])) for c in cols}   # confidence (floored)
    hit = {c: float((window[c] > 0).mean()) for c in cols}             # recent accuracy
    corr = window.corr().abs()
    div = {c: 1.0 / (1.0 + (corr[c].sum() - 1.0) / max(1, len(cols) - 1)) for c in cols}
    raw = {c: sharpe[c] * hit[c] * div[c] for c in cols}
    s = sum(raw.values())
    if s <= 0:
        w = pd.Series(1.0 / len(cols), index=cols)        # nothing recently good -> equal
    else:
        w = pd.Series({c: raw[c] / s for c in cols})
    w = w.clip(upper=MAX_WEIGHT)
    return w / w.sum() if w.sum() > 0 else w


def claude_weights(window: pd.DataFrame, date: str, log: list):
    """Ask claude-sonnet-4-6 for weights + reasoning from the trailing stats table."""
    from dotenv import load_dotenv; load_dotenv(".env", override=True)
    import anthropic
    stats = {c: {"trailing_sharpe": round(_trailing_sharpe(window[c]), 3),
                 "hit_rate": round(float((window[c] > 0).mean()), 3),
                 "trailing_return": round(float((1 + window[c]).prod() - 1), 4)} for c in window.columns}
    sys = ("You are a portfolio capital manager. Given each strategy's trailing stats, output "
           "allocation weights in [0,1] summing to <=1 (cash allowed). Favor recently-accurate, "
           "higher-Sharpe, diversifying sleeves; cut sleeves that have been losing. Output ONLY JSON "
           '{"weights":{"name":w,...},"reasoning":"<20 words"}.')
    msg = anthropic.Anthropic().messages.create(
        model="claude-sonnet-4-6", max_tokens=400,
        system=[{"type": "text", "text": sys, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": f"Date {date}. Stats: {json.dumps(stats)}"}])
    raw = msg.content[0].text
    try:
        obj = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        w = pd.Series(obj["weights"]).reindex(window.columns).fillna(0.0).clip(0, MAX_WEIGHT)
        w = w / w.sum() if w.sum() > 0 else pd.Series(1.0 / len(window.columns), index=window.columns)
        log.append({"date": date, "weights": w.round(3).to_dict(), "reasoning": obj.get("reasoning", "")})
        return w
    except Exception as e:
        log.append({"date": date, "error": str(e)[:80]})
        return mechanical_weights(window)


def run_capital_manager(sleeves: dict, mode="mechanical", rebalance="ME"):
    """sleeves: {name: daily_return_series}. Returns dict with portfolio returns/metrics,
    weight history, reasoning log (claude), and applied risk-overlay exposure."""
    from modules.portfolio_engine import metrics_from_returns
    R = pd.DataFrame(sleeves).dropna(how="any")
    rebal_dates = R.resample(rebalance).last().index
    weights = pd.DataFrame(0.0, index=R.index, columns=R.columns)
    log = []
    for dt in rebal_dates:
        window = R.loc[R.index < dt].tail(LOOKBACK)
        if len(window) < 20:
            continue
        w = claude_weights(window, str(dt.date()), log) if mode == "claude" else mechanical_weights(window)
        weights.loc[R.index >= dt, w.index] = w.values
    weights = weights.shift(1).fillna(0.0)                 # apply next day (no look-ahead)

    # portfolio return with a drawdown de-risk overlay
    port, eq, peak, expo_hist = [], 1.0, 1.0, []
    base_ret = (weights * R).sum(axis=1)
    for i, d in enumerate(R.index):
        dd = eq / peak - 1.0
        expo = DD_DERISK if dd < -DD_CAP else 1.0
        rt = base_ret.iloc[i] * expo
        port.append(rt); eq *= (1 + rt); peak = max(peak, eq); expo_hist.append(expo)
    port = pd.Series(port, index=R.index)
    return {"returns": port, "metrics": metrics_from_returns(port),
            "weights": weights, "reasoning_log": log,
            "avg_exposure": float(np.mean(expo_hist)),
            "start": str(R.index[0].date()), "end": str(R.index[-1].date()), "n_days": len(R)}
