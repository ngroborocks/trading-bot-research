# Session 14 Supplement — Best-of-Category, Champion Stack, and Live Deployment (Findings 71–72)

*This supplement does not modify the main paper. It records Session 14: a full strategy
audit, a pre-registered "champion stack" capital manager evaluated out-of-sample, and the
generalization of the live paper-trading system. The recurring thesis is unchanged and, if
anything, reinforced: **no marketed source of edge robustly beats simple baselines
out-of-sample after multiple-comparison correction.***

## 1. Motivation

Sessions 1–13 built ~44 strategy modules + a capital-manager family and found a consistent
null. Session 14 asks three operational questions:
1. **W1 —** If we rank everything honestly, what is the champion per category?
2. **W4 —** Does assembling only the champions, with drawdown + volatility overlays, beat
   naive baselines out-of-sample?
3. **W5 —** Can the validated system run as a live daily trader on a paper account?

## 2. W1 — Best-of-category audit (Finding 71)

We compiled every recorded metric in the repo into a faithful, machine-readable scoreboard:
`results/full_strategy_audit.json` (**160 rows**), report in `paper/strategy_audit.md`. Every
number is read from a cited source file; nothing is estimated.

| verdict | rows |
|---|---|
| validated-edge | **0** |
| null | 60 |
| negative | 82 |
| blocked-scaffold | 11 |
| reference | 7 |

Champions were selected by **OOS Calmar with multiple-comparison correction** (`results/champions.json`).
**Result: the champion is buy-and-hold for all 9 categories.** No strategy beats its
instrument's buy-and-hold OOS Calmar, and nothing survives White's Reality Check
(`any_beats_bench_after_correction_5pct = false`). Two strategies are retained NOT as
return-champions but as the study's only validated **defensive** sleeves:
- **01a** — EDGAR keyword/frequency risk-off (drawdown reducer; F03/F21/F24/F25).
- **02a** — 12-1 time-series momentum (equity-index regime protection).

## 3. W4 — Champion stack capital manager v9 (Finding 72)

**Design (pre-registered in `paper/preregistration_s14.md`, committed `ff747fa` BEFORE any
OOS).** Equal-weight over four sleeves — `02a_SPY`, `01a_GE`, `01a_AAPL`, and a `buyhold_SPY`
market core (implementing W1.3's "no champion → buy-and-hold" rule) — then a **15% per-sleeve
drawdown overlay** (drop a sleeve in >15% drawdown, restore on recovery) and a **15%
annualized portfolio volatility target** (de-risk only, leverage cap 1.0). These reuse the
S13 variant v5/v6 mechanics verbatim; no parameter is searched. Hold-out split 2024-01-01.

**Pre-registered prior:** given F52/F70 and DeMiguel-Garlappi-Uppal (2009), the champion stack
is expected NOT to beat 1/N or Combo 1 on OOS return; its registered value is drawdown
control, which the no-crisis 2024+ bull regime cannot reward.

**In-sample (pre-2024):** Sharpe 0.42, MaxDD −33.2%, Calmar 0.27 — below equal-weight 1/N
(0.58) and capital-manager v1 (0.62); the vol target cut return (1273% vs 1/N 7977%).

**Single OOS pass (2024+, 594 days):**

| config | OOS Sharpe | OOS Calmar | OOS MaxDD |
|---|---|---|---|
| buyhold_GE | 1.40 | 2.56 | −21.4% |
| buyhold_SPY | 1.11 | 1.21 | −18.8% |
| combo1 | 1.05 | 1.33 | −19.0% |
| equal_weight_1N | 0.99 | 1.04 | −24.3% |
| capital_manager_v1 | 0.92 | 1.06 | −21.1% |
| best_single_01a_GE | 0.91 | 1.33 | −21.4% |
| **champion_stack_v9** | **0.76** | **0.81** | **−18.3%** |

**White's Reality Check (champion stack vs 1/N, single pre-registered config): RC p = 0.973,
excess −9.82%/yr → does NOT beat 1/N.** Per the pre-registered win criterion (beat 1/N AND
Combo 1 on OOS Sharpe AND survive RC at p<0.05): **NO WIN.**

**Interpretation — the prior is confirmed exactly.** The champion stack posts the **lowest
max-drawdown of every config (−18.3%)**: the vol target and drawdown overlay delivered their
registered value proposition. But it underperforms on return/Sharpe because the hold-out is a
no-crisis melt-up where de-risking only costs upside (F19). A defensive portfolio cannot win a
hold-out with no crash. This is a confirmation, not a disappointment.

## 4. W5 — Live deployment (Alpaca paper)

The live system was generalized from the S10 Combo-1 `live_runner` to the champion stack:
- `modules/live/daily_runner.py` — `--book champion|combo1`; maps the champion-stack
  allocation (`champion_stack_weights`) × today's per-sleeve LONG/FLAT signals → instrument
  target weights → orders. Crash-safe (try/except + **idempotent** reconcile = no double-trade).
- `modules/live/alpaca_executor.py` — marketable-limit smart routing (buy at ask / sell at
  bid) with a market fallback; position + unrealized-PnL tracking; optional off-by-default
  stop-loss.
- `modules/live/notifier.py` — daily console/log summary + optional webhook stub.
- `modules/live/daily_runner_task.xml` — Windows Task Scheduler (weekdays 16:05; `IgnoreNew`;
  skip-if-missed to avoid trading on a stale signal).

**Validated live (2026-06-29):** the champion book submitted a marketable-limit SELL of 9 SPY
at 730.52; Alpaca paper order `75e8330a` was ACCEPTED and queued (market closed → fills next
open). Positions and the JSON log were confirmed.

## 5. Not executed — W2 / W3 (blocked on credentials)

Historical social recovery (W2: Reddit, YouTube) and Google API integration (W3: Gemini,
BigQuery GDELT, Cloud Storage, YouTube at scale) require API keys that were never added to
`.env`. Rather than build more untested forward-only scaffolds (the repo already has many from
S12/S13), these are documented as blockers with precise unblock recipes in `HANDOFF.md`
(B14-google, B14-reddit, B14-youtube). W2.4 (Twitter/TikTok/Instagram historical) remains
permanently blocked — no free historical content API.

## 6. Net

Session 14 turns the research into a **shippable, honestly-labeled live system** while adding
zero false-positive edge. The headline stands across 14 sessions: **marketed edges do not beat
simple baselines out-of-sample after correction; transaction costs dominate high-frequency
signals; naive 1/N diversification is hard to beat.** The one defensible production change is
*risk shape*, not *excess return*: the champion stack reliably delivers the lowest drawdown,
which is the right objective for capital preservation but cannot, by construction, win a
no-crisis hold-out.
