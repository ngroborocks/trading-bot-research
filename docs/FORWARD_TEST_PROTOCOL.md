# FORWARD_TEST_PROTOCOL.md — pre-registered evaluation of the live paper forward test

**Status: PRE-REGISTRATION (design only).** This document is written *before* any live result is
evaluated, and it is the binding rule for how the live paper account may be judged. Per
DECISIONS.md D1, pre-registration must precede any peeking. **No current live results are
evaluated in this document, and none may be evaluated before the first evaluation date below.**

**Written:** 2026-07-12. **Owner of any change:** human (boss). Any edit to dates, metrics, or
stopping rules after go-live voids the pre-registration for the affected window.

---

## 1. Why this exists

The 2024+ historical hold-out is **SPENT** — it was used for the single pre-registered
out-of-sample pass on the main study (D1) and may never be touched again for strategy
evaluation. The **live paper account is therefore the ONLY source of genuinely fresh
out-of-sample data** this project can still generate. To keep it credible, its evaluation
rules must be fixed in advance, exactly as the historical OOS pass was.

The live system is a forward test of the **capital-preservation** book (champion stack v9 —
lowest OOS max drawdown −18.3%, F72), not an income attempt (D2/D7). The question it tests is
narrow and honest: **does the deployed book's drawdown/return profile behave, on unseen forward
data, the way the backtest said it would?** — not "does it make money."

## 2. What is being forward-tested

- **Account:** Alpaca **paper** only (never real money).
- **Book:** champion stack v9 (default `--book champion`), as traded by
  `modules/live/daily_runner.py` on the weekday 16:05 schedule.
- **Benchmark:** SPY buy-and-hold over the identical window (same start date, same costs
  concept). Secondary reference: the champion stack's own backtest expectation (F72).

## 3. Pre-registered dates

- **Go-live:** **2026-06-30** (first live champion-stack run; validated order flow).
- **First evaluation:** **2026-10-01** (≈ one quarter of live data).
- **Subsequent evaluations:** quarterly thereafter (2027-01-01, 2027-04-01, …), each using only
  data available at that date.

### No-early-peeking clause (binding)

**No performance evaluation, metric computation, ranking, or go/no-go judgment of the live
results may occur before 2026-10-01.** Reading a single day's `logs/live/daily_*.json` for
**operational health** (did the run execute, any errors, are positions sane) is permitted and
expected — that is monitoring, not evaluation. What is forbidden before the evaluation date is
computing the Section 4 metrics, comparing to SPY for a verdict, or changing the book/weights in
response to observed P&L. Curiosity about "how is it doing" is exactly the peeking this clause
exists to prevent.

## 4. Metrics (fixed now)

Computed at each evaluation date over the full live window to date, **net of the frozen costs**
already baked into the system (commission 0.1%, slippage 0.05%):

| Metric | Definition | Why |
|---|---|---|
| **Max drawdown vs SPY** | peak-to-trough of live equity vs SPY B&H over the same window | the book's *only* claimed edge is drawdown reduction (F72) — this is the primary metric |
| **Calmar** | annualized return ÷ |max drawdown| | risk-adjusted return the preservation objective cares about |
| **Sharpe** | annualized mean / std of daily returns | standard comparability |
| **Turnover** | traded notional ÷ equity, annualized | cost realism check; the book should be low-turnover |

Primary metric = **max drawdown vs SPY**. The others are context, not the headline.

## 5. Success / stopping rules (fixed now)

- **Consistent with backtest (pass):** live max drawdown is **≤ SPY's** over the window (the
  preservation claim holds forward). Reported as "forward test consistent with F72"; no action.
- **Inconclusive:** window too short or too calm to distinguish (e.g., no drawdown episode of
  any size yet). Reported honestly as inconclusive; continue, do not over-interpret.
- **Contradicts backtest (documented null / escalation):** live max drawdown materially
  **exceeds** SPY's over a window that contained a real drawdown episode. This does not trigger
  an automatic change — it triggers a **written finding** and a boss decision (D2 reversal is a
  human call). Never silently re-tune the live book in response.
- **Absolute guardrail (already in code, restated):** the book is capital-preservation on a
  paper account; there is no P&L threshold that authorizes switching to real money — that is a
  human decision gated on an edge surviving correction on fresh data (D7), which this forward
  test alone cannot establish.

## 6. Known data-quality gaps in the live window (disclosed now)

- **Skipped runs 2026-07-01 and 2026-07-02:** the scheduled task was registered
  interactive-logon-only, so it silently skipped on days no one was logged in — no log exists
  for those two weekdays. Fix prepared (G5 / RUNBOOK S4U change; needs one elevated command).
  These two missing days are a **known gap in the live series** and must be noted at evaluation;
  they are not a drawdown or an error, just absent observations. Because the runner is
  idempotent toward target, the missed days did not cause drift.
- **Signal staleness:** signals are as-of the latest *cached* daily bar (stamped `signal_date`
  in each log), which can lag the run date; this is a property of the system, disclosed, not a
  defect introduced by the forward test.
- Any future skipped/errored run must be logged here (or in the weekly digest, T09) at
  evaluation time — the forward-test record is only as honest as its gap disclosure.

## 7. What this document does NOT do

- It does not evaluate current results (that starts 2026-10-01).
- It does not change any book, weight, allocation, or schedule.
- It does not touch the 2024+ historical holdout (spent, untouchable).

Cross-refs: DECISIONS.md D1/D2/D7 · HANDOFF.md "Current state" · `modules/live/RUNBOOK.md` ·
`paper/supplements/session_14_findings.md` (F72) · BACKLOG T09 (weekly digest), T15 (this doc).
