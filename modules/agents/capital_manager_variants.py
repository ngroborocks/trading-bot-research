"""
capital_manager_variants.py — Session 13 pre-registered variants v2-v8 (WS4).

Designs LOCKED in paper/preregistration_s13.md (committed before any OOS). Each
variant is a function returning a daily portfolio RETURN STREAM (no-look-ahead:
weights/positions use only data < t and are applied shifted). One module, seven
functions, rather than seven near-duplicate files (CLAUDE.md: simplicity).

Sleeve universes: STRAT8 (the 8 daily strategy sleeves, via run_capital_manager.
build_sleeves) and ASSET6 (6 asset-class ETF buy&hold streams).
"""
import numpy as np
import pandas as pd

from modules import data_loader
from modules.strategies.long_term import module_01a_edgar_algo as m01a
from modules.strategies.long_term import module_02a_momentum as m02a
from modules.strategies.long_term import module_04_tfidf as m04
from modules.strategies.long_term import module_03_multisource_news as m03
from modules.strategies.long_term import module_09_expanded_news as m09

CAP = 100_000
COST = 0.0015
RF = 0.04
ASSET6 = ["SPY", "IWM", "TLT", "GLD", "VNQ", "EFA"]

# per-instrument specialist strategies (for v3 consensus)
SPECIALISTS = {
    "GE":   [(m01a, {}, 30), (m02a, {}, 252), (m04, {}, 30)],
    "AAPL": [(m01a, {}, 30), (m02a, {}, 252),
             (m03, {"sources": ("edgar", "gdelt", "nyt")}, 30), (m09, {}, 30)],
    "SPY":  [(m02a, {}, 252)],
}


def _close_ret(ticker, allow_holdout):
    df = data_loader.load(ticker, include_holdout=allow_holdout) if allow_holdout else data_loader.load(ticker)
    return df["Close"].pct_change().fillna(0.0).rename(ticker), df


def build_asset6(allow_holdout=False):
    return {t: _close_ret(t, allow_holdout)[0] for t in ASSET6}


def strategy_positions(mod, kwargs, ticker, allow_holdout):
    """Daily long(1)/flat(0) target of a strategy — replicates BacktestEngine's
    strategy_func(data[:i+1], i) call (no look-ahead). Used by v3."""
    df = data_loader.load(ticker, include_holdout=allow_holdout) if allow_holdout else data_loader.load(ticker)
    sfunc = mod.make_strategy(ticker, df, initial_capital=CAP, **kwargs)
    pos = np.zeros(len(df))
    for i in range(len(df)):
        t = sfunc(df.iloc[:i + 1], i)
        pos[i] = 1.0 if (t is not None and t > 0) else 0.0
    return pd.Series(pos, index=df.index)


# ---------------------------------------------------------------------------
# Generic no-look-ahead monthly-rebalanced portfolio harness
# ---------------------------------------------------------------------------

def monthly_portfolio(returns_df, weight_fn, lookback=63, cost=COST):
    """weight_fn(trailing_window_df) -> weight Series over columns. Monthly rebal,
    weights .shift(1), cost on turnover."""
    R = returns_df.dropna(how="any")
    W = pd.DataFrame(0.0, index=R.index, columns=R.columns)
    for dt in R.resample("ME").last().index:
        win = R.loc[R.index < dt].tail(lookback)
        if len(win) < 20:
            continue
        w = weight_fn(win).reindex(R.columns).fillna(0.0)
        W.loc[R.index >= dt, :] = w.values
    W = W.shift(1).fillna(0.0)
    turn = W.diff().abs().sum(axis=1).fillna(0.0)
    return ((W * R).sum(axis=1) - cost * turn).rename("ret")


def _w_inverse_vol(win):
    vol = win.std().replace(0, np.nan)
    inv = (1.0 / vol).fillna(0.0)
    return inv / inv.sum() if inv.sum() > 0 else pd.Series(1.0 / len(win.columns), index=win.columns)


def _w_gmv(win):
    """Long-only global minimum variance with diagonal shrinkage."""
    try:
        from sklearn.covariance import LedoitWolf
        cov = LedoitWolf().fit(win.values).covariance_
    except Exception:
        cov = np.cov(win.values, rowvar=False)
        cov += np.eye(len(cov)) * np.trace(cov) / len(cov) * 0.1
    try:
        inv = np.linalg.pinv(cov)
        w = inv.sum(axis=1)
        w = np.clip(w, 0, None)
        w = w / w.sum() if w.sum() > 0 else np.ones(len(w)) / len(w)
    except Exception:
        w = np.ones(cov.shape[0]) / cov.shape[0]
    return pd.Series(w, index=win.columns)


# ---------------------------------------------------------------------------
# The seven variants — each returns a daily return Series
# ---------------------------------------------------------------------------

def cm_v2_diverse_assets(allow_holdout=False):
    return monthly_portfolio(pd.DataFrame(build_asset6(allow_holdout)), _w_inverse_vol)


def cm_v3_consensus_gating(allow_holdout=False):
    inst_ret = {}
    for inst, specs in SPECIALISTS.items():
        bh, _ = _close_ret(inst, allow_holdout)
        pos = pd.concat([strategy_positions(mod, kw, inst, allow_holdout) for mod, kw, _ in specs], axis=1)
        consensus = (pos.mean(axis=1) > 0.5).astype(float)        # majority long
        cpos = consensus.shift(1).fillna(0.0)
        turn = cpos.diff().abs().fillna(0.0)
        inst_ret[inst] = (cpos * bh - COST * turn).rename(inst)
    R = pd.DataFrame(inst_ret).dropna(how="any")
    return (R.mean(axis=1)).rename("ret")                          # equal-weight 3 instruments


def _regime_series(index, allow_holdout):
    spy = data_loader.load("SPY", include_holdout=allow_holdout) if allow_holdout else data_loader.load("SPY")
    vix = data_loader.load("VIX", include_holdout=allow_holdout) if allow_holdout else data_loader.load("VIX")
    ma200 = spy["Close"].rolling(200).mean()
    bull = (spy["Close"] > ma200)
    v = vix["Close"].reindex(spy.index).ffill()
    reg = pd.Series("SIDEWAYS", index=spy.index)
    reg[bull & (v < 25)] = "BULL"
    reg[(~bull) | (v > 30)] = "BEAR"
    return reg.reindex(index).ffill().shift(1).fillna("SIDEWAYS")


def cm_v4_regime_conditional(allow_holdout=False):
    from run_capital_manager import build_sleeves
    R = pd.DataFrame(build_sleeves(allow_holdout)).dropna(how="any")
    reg = _regime_series(R.index, allow_holdout)
    mom = [c for c in R.columns if c.startswith("02a")]
    defn = [c for c in R.columns if c.startswith("01a") or c.startswith("04")]
    W = pd.DataFrame(0.0, index=R.index, columns=R.columns)
    for c in R.columns:
        W[c] = 1.0 / len(R.columns)                                # SIDEWAYS = equal
    bull, bear = reg == "BULL", reg == "BEAR"
    for c in R.columns:
        W.loc[bull, c] = (0.6 / len(mom)) if c in mom else (0.4 / (len(R.columns) - len(mom)))
        W.loc[bear, c] = (0.6 / len(defn)) if c in defn else (0.4 / (len(R.columns) - len(defn)))
    W = W.shift(1).fillna(1.0 / len(R.columns))
    turn = W.diff().abs().sum(axis=1).fillna(0.0)
    return ((W * R).sum(axis=1) - COST * turn).rename("ret")


def cm_v5_drawdown_overlay(allow_holdout=False, x=0.10):
    from run_capital_manager import build_sleeves
    R = pd.DataFrame(build_sleeves(allow_holdout)).dropna(how="any")
    eq = (1 + R).cumprod()
    dd = eq / eq.cummax() - 1.0
    active = (dd.shift(1) > -x).astype(float)                       # in DD>x -> drop (use t-1)
    W = active.div(active.sum(axis=1).replace(0, np.nan), axis=0)
    W = W.fillna(1.0 / R.shape[1])
    turn = W.diff().abs().sum(axis=1).fillna(0.0)
    return ((W * R).sum(axis=1) - COST * turn).rename("ret")


def cm_v6_vol_target(allow_holdout=False, target=0.15, window=63):
    from run_capital_manager import build_sleeves
    R = pd.DataFrame(build_sleeves(allow_holdout)).dropna(how="any")
    base = R.mean(axis=1)                                           # equal-weight base
    rvol = base.rolling(window).std().shift(1) * np.sqrt(252)
    expo = (target / rvol).clip(upper=1.0).fillna(1.0)             # de-risk only (cap 1.0)
    return (base * expo).rename("ret")


def cm_v7_min_variance(allow_holdout=False):
    from run_capital_manager import build_sleeves
    R = pd.DataFrame(build_sleeves(allow_holdout)).dropna(how="any")
    return monthly_portfolio(R, _w_gmv, lookback=252)


def cm_v8_narrative_aware(allow_holdout=False):
    raise NotImplementedError(
        "v8 narrative_aware is forward-only: no free historical social-narrative data "
        "exists (S12 B12-social), so it cannot be backtested. Design locked in "
        "preregistration_s13.md; evaluate once forward social data accumulates.")


VARIANTS = {
    "v2_diverse_assets": cm_v2_diverse_assets,
    "v3_consensus_gating": cm_v3_consensus_gating,
    "v4_regime_conditional": cm_v4_regime_conditional,
    "v5_drawdown_overlay_05": lambda h=False: cm_v5_drawdown_overlay(h, 0.05),
    "v5_drawdown_overlay_10": lambda h=False: cm_v5_drawdown_overlay(h, 0.10),
    "v5_drawdown_overlay_15": lambda h=False: cm_v5_drawdown_overlay(h, 0.15),
    "v5_drawdown_overlay_20": lambda h=False: cm_v5_drawdown_overlay(h, 0.20),
    "v6_vol_target": cm_v6_vol_target,
    "v7_min_variance": cm_v7_min_variance,
}
