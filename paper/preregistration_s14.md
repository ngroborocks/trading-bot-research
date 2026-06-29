# Pre-Registration — Session 14 Champion-Stack Capital Manager (v9)

**Committed BEFORE any out-of-sample (2024+) evaluation of the champion stack.** Once
this file is committed, the champion stack's OOS test is run exactly once; no design or
parameter is changed after seeing OOS results. This document is the contract. It extends
the S13 protocol (`preregistration_s13.md`) to the W1.3 champion set.

## Motivation

W1 (Finding 71, `results/champions.json`) audited all 160 recorded strategy rows and
found **no category has a strategy that robustly beats buy-and-hold OOS after
multiple-comparison correction.** Two strategies are retained NOT as return-champions but
as the study's only validated **defensive** sleeves:
- **01a** — EDGAR keyword/frequency risk-off (drawdown reducer; F03/F21/F24/F25).
- **02a** — 12-1 time-series momentum (equity-index regime protection).

W4 asks: does assembling *only* these validated sleeves plus a buy-and-hold core, with a
drawdown overlay and a volatility target, produce a portfolio that beats naive baselines
out-of-sample? This is the production "champion stack" the live system (W5) will trade.

## Champion stack design (LOCKED) — `capital_manager_v9_champions`

**Sleeve universe (fixed, from `results/champions.json`):**
- `02a_SPY` — momentum champion sleeve (the category's best; 12-1 momentum on SPY).
- `01a_GE` — EDGAR champion sleeve on GE (the study's single best validated signal).
- `01a_AAPL` — EDGAR champion sleeve on AAPL (2nd validated name).
- `buyhold_SPY` — a buy-and-hold market core, representing W1.3's "no champion → use B&H"
  rule for every category without a champion (news, keyword, intraday, alt-data, stat-arb,
  concepts). SPY chosen as the broad-market default. (Note: SPY appears in both `02a_SPY`
  and `buyhold_SPY`; this is intentional — half the SPY exposure is momentum-timed, half is
  always-in. Documented honestly, not hidden.)

All four sleeve return streams are produced by the SAME locked `BacktestEngine`
(`sleeve_returns` / `build_sleeves` for the strategy sleeves; `Close.pct_change()` for the
B&H core), so engine params are unchanged (capital 100k, commission 0.1%, slippage 0.05%).

**Allocation rule (no look-ahead, all overlays use `.shift(1)`):**
1. **Base:** equal weight (¼ each) across the 4 sleeves.
2. **Drawdown overlay (X = 15%):** set a sleeve's weight to 0 on any day its own trailing
   drawdown (from its running peak, evaluated at t−1) is deeper than −15%; restore when it
   recovers to within −15%; renormalize across surviving sleeves. (Identical mechanic to
   S13 variant v5 at X=0.15.)
3. **Volatility target (15% annualized):** scale the *total* exposure of the
   drawdown-overlaid portfolio so its trailing-63-day annualized volatility equals 15%,
   leverage capped at 1.0 (de-risk only — no borrowing; paper account). (Identical mechanic
   to S13 variant v6.)

Transaction cost 0.0015 × turnover on the weight changes (same as S13 variants). Hold-out
split = 2024-01-01.

**Fixed parameters (no tuning after this commit):** X = 15%, vol target = 15%, vol window
= 63 days, cost = 0.0015. These are the values named in the W4.1 task spec and the S13
variant defaults; they are NOT searched.

## Evaluation protocol

1. **W4.2 — in-sample (pre-2024):** build the champion stack; compute in-sample metrics;
   compare against (a) best single champion `01a_GE`, (b) equal-weight all-8-sleeve 1/N
   (STRAT8), (c) Combo 1, (d) capital_manager v1. Save `results/champion_stack_insample.json`.
   Commit results.
2. **W4.3 — single OOS pass (2024+):** only then, run the OOS pass ONCE for the champion
   stack + the four comparators + buy-and-hold (SPY, GE). White's Reality Check (stationary
   block bootstrap, ≥2000 resamples, block 21) of the champion stack vs the equal-weight 1/N
   benchmark on OOS mean-return differential. No design changes after this point. Save
   `results/champion_stack_oos.json` + `results/s14_reality_check.json`. Finding F72.
3. **Primary metric:** OOS Sharpe (secondary: OOS Calmar, OOS MaxDD).
4. **Win criterion (strict):** the champion stack "wins" only if it beats BOTH equal-weight
   1/N AND Combo 1 on OOS Sharpe **and** survives White's Reality Check at p<0.05.

## Pre-registered prior (stated before seeing OOS)

Given F52, F70, and DeMiguel-Garlappi-Uppal (2009), the honest prior is that **the champion
stack does NOT robustly beat equal-weight 1/N or Combo 1 out-of-sample on return.** Its
registered value proposition is **drawdown control** — the vol target and drawdown overlay
are built to cut losses in a crisis, and the 2024+ OOS window is a no-crisis bull regime
(F19) that cannot reward that protection. We therefore expect the champion stack to roughly
*match* the baselines OOS while showing a *smaller max drawdown and lower realized vol*, and
to **underperform on raw return** (the overlays cost upside in a melt-up). A null
return-result is registered here as a confirmation, not a disappointment; any apparent
return-win is to be treated with extra suspicion and must clear the reality check.
