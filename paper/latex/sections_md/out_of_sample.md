## Section 7. Out-of-Sample Validation

### 7.1 Hold-out methodology

Throughout development, all data on or after 2024-01-01 was treated as a sealed
hold-out (the `BacktestEngine` was instrumented to raise on accidental use, per
the hold-out discipline of Section 2). The out-of-sample (OOS) evaluation in
this section is the first and only contact with that period.

Because every strategy in the study is strictly causal — signals are computed on
`data[:i+1]` and entered with `.shift(1)`, so no decision uses future
information — the in-sample (IS) and OOS results are produced by a single
*continuous* backtest rather than by retraining or re-fitting on the hold-out.
Each strategy is run once over its full history through the identical locked
engine (capital $100k, commission 0.1%, slippage 0.05%); the resulting equity
curve is then split at 2024-01-01. The IS sub-period is therefore numerically
identical to the development backtests of Sections 3–6 — splitting a causal
equity curve changes nothing before the split point — and the OOS sub-period is
a genuine forward test on data never seen during model and parameter selection.
The OOS window runs from 2024-01-02 to 2026-05-15, approximately 2.4 years, or
594–595 trading days depending on the instrument's calendar (Finding 19).

This design has a deliberate consequence: the OOS test can confirm that a
strategy *generalizes* — that it does not collapse on unseen data — but the
character of the hold-out regime determines *which* of a strategy's properties
can be tested. As we show below, the 2024-2026 window is a bull market, which
limits what can be concluded about signals whose stated purpose is
drawdown reduction.

### 7.2 In-sample versus out-of-sample results (Finding 19)

Table 7.1 reports IS and OOS risk-adjusted metrics for the seven headline
daily strategies: time-series (12-1) momentum on SPY and AAPL, the EDGAR
keyword signal on GE and AAPL, buy-and-hold on SPY and GE, and the equal-weight
Combo 1 (momentum-SPY + EDGAR-GE). All figures are taken directly from
`results/phase_e.json`.

**Table 7.1 — In-sample vs out-of-sample performance (Finding 19).**

| Strategy | IS Sharpe | IS MaxDD | IS Calmar | OOS Sharpe | OOS MaxDD | OOS Calmar |
|---|---|---|---|---|---|---|
| 02a SPY momentum  | 0.3796 | −33.71% | 0.2558 | 1.0132 | −18.75% | 1.1028 |
| 02a AAPL momentum | 0.3856 | −83.64% | 0.1408 | 0.2028 | −33.36% | 0.1830 |
| 01a GE EDGAR      | 0.3289 | −57.13% | 0.1588 | 0.9061 | −21.36% | 1.3318 |
| 01a AAPL EDGAR    | 0.4463 | −80.08% | 0.1828 | 0.6029 | −30.77% | 0.5715 |
| buy & hold SPY    | 0.3838 | −54.66% | 0.1802 | 1.1055 | −18.72% | 1.2061 |
| buy & hold GE     | 0.2882 | −85.51% | 0.0992 | 1.3973 | −21.36% | 2.5606 |
| **Combo 1 equal** | 0.3613 | −28.50% | 0.2948 | 1.0533 | −18.99% | 1.3334 |

Four conclusions follow.

**(1) The hold-out was a strong bull market.** Buy-and-hold Sharpe rises from the
0.29–0.38 range in-sample to 1.1055 (SPY) and 1.3973 (GE) out-of-sample, with
shallow drawdowns of −18.72% and −21.36% respectively. For a suite of signals
designed as drawdown reducers, this is the least favourable regime in which to
be evaluated: there were no large drawdowns to reduce.

**(2) No active strategy beat buy-and-hold out-of-sample.** In a regime without a
crisis, any time spent in cash is pure opportunity cost. On SPY, the momentum
strategy (OOS Sharpe 1.0132) trails buy-and-hold (1.1055); on GE, the EDGAR
strategy (0.9061) trails buy-and-hold (1.3973) substantially. This is fully
consistent with the recurring finding (Findings 01, 03) that these signals
protect against downside and, absent downside, only forgo return.

**(3) The signals generalized — nothing overfit catastrophically.** Every
strategy that was sound in-sample remained sound out-of-sample; most posted
*higher* OOS Sharpe ratios than IS, carried by the bull tailwind. No strategy
exhibited the sharp IS-to-OOS collapse that would signal overfitting.

**(4) Combo 1 equal-weight generalized best.** The equal-weight combination
improved its Calmar ratio from 0.2948 in-sample to 1.3334 out-of-sample and
posted the lowest OOS drawdown of any active strategy, −18.99%, while tracking
buy-and-hold's risk-adjusted return (OOS Sharpe 1.0533). Naive 1/N
diversification (Finding 18; DeMiguel, Garlappi and Uppal, 2009) held out of
sample. The clearest degradation is 02a momentum on AAPL, whose Sharpe falls
from 0.3856 to 0.2028 (Calmar 0.1408 → 0.1830): single-name momentum was the
least robust component, neither protecting (−33.36% OOS drawdown) nor keeping
pace, consistent with the instrument-routing thesis that momentum belongs on
indices rather than single names.

### 7.3 The critical limitation of a bull hold-out

The result above establishes robustness, not edge. The central value
proposition of the EDGAR and momentum signals — reducing drawdown during a
2008- or 2020-style crisis — is, by construction, untestable in a hold-out that
contains no such crisis. A bull market rewards continuous exposure, so a
risk-off signal can only cost return; the 2024-2026 window therefore cannot
reward the very property the signals were built to provide. The OOS test
confirms the signals are robust and not overfit, but a fair test of their *edge*
would require an out-of-sample bear market, which this hold-out does not supply
(Finding 19). We foreground this as the principal threat to validity for the
risk-management claim.

### 7.4 Supplemental bear-market sub-period analysis (Finding 19b)

To isolate the drawdown-reduction edge that the bull hold-out cannot test, we
ran the same locked strategies as continuous causal backtests over the full
history and sliced their equity curves to the three major in-sample bear
markets — all pre-2024, and therefore *not* part of the hold-out. For each
window we report the drawdown delta, defined as `strategy_MaxDD −
buyhold_MaxDD` on the same instrument, where a positive value denotes a
shallower (better) drawdown. The combination is benchmarked against a 50/50
GE+SPY buy-and-hold. All figures are taken directly from
`results/bear_windows.json`.

**Table 7.2 — Drawdown reduction in in-sample bear markets (Finding 19b).**

| Bear window | Strategy | Total return | Max DD | Buy & hold DD | DD delta |
|---|---|---|---|---|---|
| Dot-com 2000–2002    | 01a EDGAR (GE)      | −31.14% | −46.25% | −61.87% | +15.62 pp |
| Dot-com 2000–2002    | 02a Momentum (SPY)  | −6.46%  | −13.18% | −47.52% | +34.34 pp |
| Dot-com 2000–2002    | Combo (equal)       | −18.05% | −28.50% | −54.08% | +25.58 pp |
| GFC 2007-10–2009-06  | 01a EDGAR (GE)      | −24.82% | −27.35% | −82.70% | **+55.35 pp** |
| GFC 2007-10–2009-06  | 02a Momentum (SPY)  | −14.46% | −15.54% | −55.19% | +39.65 pp |
| GFC 2007-10–2009-06  | Combo (equal)       | −18.39% | −19.80% | −71.19% | +51.39 pp |
| COVID 2020-02–2020-06| 01a EDGAR (GE)      | −15.81% | −21.79% | −58.24% | +36.45 pp |
| COVID 2020-02–2020-06| 02a Momentum (SPY)  | −13.40% | −33.71% | −33.72% | +0.01 pp |
| COVID 2020-02–2020-06| Combo (equal)       | −14.17% | −27.68% | −44.26% | +16.58 pp |

The signals reduced crisis drawdowns in every *slow-developing* bear market —
precisely the edge the bull OOS could not show. The strongest case is the
Global Financial Crisis: the EDGAR signal cut GE's drawdown by 55.35
percentage points (−82.70% → −27.35%), momentum cut SPY's by 39.65 points
(−55.19% → −15.54%), and the equal-weight combination landed at −19.80% against
a −71.19% blended buy-and-hold, a 51.39-point improvement. The dot-com window
shows the same pattern at smaller magnitude (EDGAR +15.62 pp, momentum
+34.34 pp, combo +25.58 pp).

The one clear failure is momentum during the COVID flash-crash, where the
drawdown delta is +0.01 pp: a 252-day trend signal is structurally too slow to
flip risk-off before a February–March gap-down, so it absorbed essentially the
full SPY drawdown (−33.71% vs −33.72%). The filing-driven EDGAR exits, by
contrast, still cushioned GE in the same shock (+36.45 pp). The net reading is
that these strategies reduce drawdown most against grinding bear markets and
least against sudden shocks, and that the combination inherits both behaviours
from its components. This sub-period analysis is the best available in-sample (ex-post-selected, not out-of-sample)
evidence for the signals' core value proposition — evidence that the 2024-2026
hold-out, by the accident of its regime, could not itself provide.

---

