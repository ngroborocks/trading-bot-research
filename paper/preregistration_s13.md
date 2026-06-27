# Pre-Registration — Session 13 Capital-Manager Variants

**Committed BEFORE any out-of-sample (2024+) evaluation.** Once this file is committed,
each variant's OOS test is run exactly once; no design or parameter is changed after
seeing OOS results. This document is the contract.

## Motivation (what F52 taught us)

In Session 12 the v1 capital manager beat equal-weight *in-sample* (Sharpe 0.62 vs 0.58)
but **lost out-of-sample** (0.92 vs equal 0.99 vs Combo 1 1.05). Diagnosed overfit modes:
- **M1 — performance-chasing:** weights ∝ trailing Sharpe chase recent winners whose edge
  does not persist.
- **M2 — false diversification:** the 8 sleeves are mostly correlated AAPL/GE/SPY strategies,
  so "diversified" weighting still concentrated risk → worse drawdown than the 2-instrument Combo 1.
- **M3 — selection bias:** picking the best allocator in-sample inflates its apparent edge.

Every variant below is designed to attack one or more of these, and the protocol (single
OOS pass + White's Reality Check across ALL configs) directly addresses M3.

## Sleeve universes (fixed)

- **STRAT8** (strategy sleeves, daily return streams): `01a_GE, 01a_AAPL, 02a_SPY, 02a_GE,
  02a_AAPL, 04_GE, 03_AAPL, 09_AAPL` — identical to F51/F52.
- **ASSET6** (asset-class buy&hold sleeves): `SPY` (US large), `IWM` (US small), `TLT` (bonds),
  `GLD` (gold/commodity), `VNQ` (real estate), `EFA` (international). Survivorship-free (ETFs).

All variants: monthly rebalance, weights `.shift(1)` (no look-ahead), transaction cost
0.0015 × turnover, scored with `portfolio_engine.metrics_from_returns`. Hold-out split =
2024-01-01. Engine params unchanged.

## Variant designs (LOCKED)

- **v2 `diverse_assets`** — inverse-volatility (risk-parity) weights over **ASSET6**, 63-day
  trailing vol, renormalized monthly. *Attacks M2 with genuinely uncorrelated assets.*
- **v3 `consensus_gating`** — over **STRAT8** grouped by instrument (GE: 01a/02a/04_GE;
  AAPL: 01a/02a/03/09_AAPL; SPY: 02a_SPY). For each instrument take a long position only when
  a **majority** of that instrument's specialist strategies are simultaneously long (extracted
  daily target positions, `.shift(1)`); equal-weight across the 3 instruments' consensus
  positions. *Attacks M1: trade only on agreement, not on trailing performance.*
- **v4 `regime_conditional`** — rule-based regime from SPY vs its 200-day MA and VIX
  (`.shift(1)`): **BULL** = SPY>200MA and VIX<25; **BEAR** = SPY<200MA or VIX>30; **SIDEWAYS**
  = otherwise. Per-regime weight maps over STRAT8: BULL → momentum sleeves (02a_*) weight 0.6,
  rest 0.4 equal; BEAR → EDGAR risk-off sleeves (01a_*, 04_GE) 0.6, rest 0.4; SIDEWAYS → equal.
  Rules are fixed a-priori (no fitting). *Attacks M1/M2 with state-dependent diversification.*
- **v5 `drawdown_overlay`** — equal-weight STRAT8 base; set a sleeve's weight to 0 whenever it
  is in a drawdown deeper than **X** from its own trailing peak, restore when it recovers to
  within X; renormalize survivors. Pre-registered **X ∈ {5%, 10%, 15%, 20%}** (4 sub-configs,
  all reported). *Attacks M1 with a symmetric, rule-based cut/re-add (no performance chasing).*
- **v6 `vol_target`** — equal-weight STRAT8 base, then scale **total** exposure so trailing-63d
  annualized portfolio vol = **15%**, leverage capped at 1.0 (de-risk only; no borrowing — paper
  account). *Tests whether vol-targeting beats fixed-size.*
- **v7 `min_variance`** — long-only global minimum-variance (Markowitz GMV) over STRAT8 on a
  rolling **252-day** covariance with diagonal shrinkage (Ledoit-Wolf if available), negatives
  clipped to 0 and renormalized, monthly. *Proper portfolio theory at sleeve scale.*
- **v8 `narrative_aware`** — v1 mechanical weights tilted by social-narrative state: a sleeve's
  weight ×(1−0.5·euphoria) when its instrument's crowd narrative is euphoric, ×(1+0.5·capitulation)
  when capitulating, renormalized. **NO free historical social data exists (S12 B12-social), so
  this variant CANNOT be backtested. It is pre-registered as a forward-only SCAFFOLD and will
  report NO OOS number** — its design is locked here for future evaluation once forward social
  data accumulates (≥3–6 months).

## Evaluation protocol

1. Build each variant; compute **in-sample** (pre-2024) metrics; commit results + Findings 62–68.
2. Only then run the **single OOS pass** (2024+) for all numeric variants + v1 + equal-weight +
   Combo 1. No design changes after this point.
3. **Primary metric:** OOS Sharpe (secondary: OOS Calmar, OOS MaxDD).
4. **Win criterion (strict):** a variant "wins" only if it beats BOTH equal-weight AND Combo 1
   on OOS Sharpe **and** survives White's Reality Check (stationary block bootstrap, ≥2000
   resamples) at adjusted p<0.05 across the full set of configs tried (≈13: v2,v3,v4,v5×4,v6,v7
   + v1; v8 excluded as un-backtestable). F69 = OOS scoreboard, F70 = reality-check result.

## Pre-registered prior (stated before seeing OOS)

Given F52 and DeMiguel-Garlappi-Uppal (2009), the honest prior is that **no variant robustly
beats equal-weight out-of-sample**, and that the 2024+ bull regime (no crisis, per F19/F52)
cannot reward the drawdown-protection that the more defensive variants (v4 BEAR map, v5, v6)
are built for. We register this expectation so that a null result is reported as a confirmation,
not a disappointment, and any apparent winner is treated with extra suspicion.
