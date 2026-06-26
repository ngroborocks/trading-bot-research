## Section 9. Conclusion

A disciplined, single-engine comparison — fourteen single-strategy modules, an
LLM-agent layer, and a capital-allocation layer all routed through one identical
`BacktestEngine` (capital $100k, commission 0.1%, slippage 0.05%, strictly causal
signals) — yields a consistent, deflationary result: the most heavily marketed
sources of edge do *not* beat simple baselines, while the repeatable wins are
unglamorous.

On the marketed side, every richer construct failed to improve on a naive
alternative. ML and LLM sentiment on SEC filings converged: keywords (01a),
zero-shot and fine-tuned FinBERT, DistilBERT, TF-IDF + logistic regression (04),
and `claude-sonnet-4-6` per-filing reasoning (01c-iii) all land at the identical
−57.1% GE maximum drawdown, with the keyword baseline best on return (Findings
08, 09, 12). The best *classifier* — TF-IDF, macro-F1 0.351 — is not the best
*trader*, and even Claude's differentiated bearish calls trade marginally worse
than keywords (GE Calmar 0.15 vs 0.16). Multi-source news sentiment monotonically
hurt: adding GDELT and NYT to EDGAR moved AAPL return from 166,992% to 132,013%,
and a fourth source (Benzinga) lowered it to 103,734% with no drawdown
improvement (Findings 11, 15), a result that holds on GE too (Finding 11b).
High-frequency intraday signals are structurally unprofitable at retail cost: at
0.15% per fill the factor `(0.9985)^N` dominates, so the ~4,900-trade technical
strategy (module 05) loses 99.9% while the 46-trade daily-news overlay (module
06) returns +106.6% — and *upgrading* to second-level timestamps (module 10,
2,098 trades) made performance *worse*, −92.2% (Findings 13b, 16). Finally, the
LLM-agent layer unlocked no alpha: every specialist agent and its algorithmic
equivalent posted a Sharpe of at most zero over the hard GE 2015–2023 window, and
an all-agent portfolio was negative-Sharpe under every allocator (Findings 17,
18).

The repeatable wins are three, and each is mundane. First, the edge in the EDGAR
signal lives in a **filing-frequency-spike detector**, not in any sentiment or
reasoning layer — which is why five text methods converge to the same −57.1%
drawdown (Findings 09, 12). Second, **time-series (12-1) momentum on a broad
index** is the only price signal to beat buy-and-hold on a risk-adjusted basis:
SPY Calmar 0.2558 versus 0.1802, drawdown cut from −54.66% to −33.71% (Finding
10). Third, **equal-weight (1/N) diversification** of instrument-routed sleeves
is the best result in the study: Combo 1 (momentum-SPY + EDGAR-GE) reaches Calmar
0.2948 in-sample, beating both standalones and beating risk-parity (0.17) and
Kelly (0.21), and generalizes out-of-sample to Calmar 1.3334 with the lowest
out-of-sample drawdown of any active strategy, −18.99% (Findings 18, 19;
DeMiguel, Garlappi and Uppal, 2009).

The strongest single piece of evidence for the signals' stated value
proposition — drawdown reduction — is the bear-market sub-period analysis
(Finding 19b), not the headline out-of-sample test. The 2024–2026 hold-out was a
bull market and could only penalise risk-off signals; but sliced over the three
in-sample crises the same signals cushion drawdowns substantially. The clearest
case is the Global Financial Crisis, where the EDGAR signal cut GE's drawdown by
55.35 percentage points, from −82.70% to −27.35%, and the equal-weight
combination landed at −19.80% against a −71.19% blended buy-and-hold. The one
structural failure — momentum in the COVID flash-crash (+0.01 pp; a 252-day trend
rule is too slow to flip before a gap-down) — sharpens rather than weakens the
reading: these strategies reduce drawdown most against grinding bears and least
against sudden shocks. The honest summary is that we have demonstrated
*robustness* out-of-sample and *edge* only in-sample; the two have not yet been
shown together on the same unseen data.

---

## Section 10. Future Work

The most important next step follows from the principal threat to validity:
**obtain an out-of-sample bear market.** The 2024–2026 hold-out contained no
crisis, so the drawdown-reduction edge of Finding 19b remains an in-sample
result. Sealing a future bear-market hold-out — or re-evaluating on the next
genuine crisis as it occurs — is the only way to test robustness and edge
together on the same unseen data.

Several extensions would shore up the weakest links. (i) **Expand the EDGAR
label set across many tickers with issuer anonymization.** Scaling the labels 14×
(Finding 12b) did not raise the text-model ceiling; it merely relocated the
artifact, with the classifier learning issuer identity (`'delta air'`, an airline
CEO's name, a company's SEC CIK) rather than financial semantics. A larger corpus
with names, dates, and CIKs stripped is needed to test whether *any* learnable
text signal exists once these identity and period artifacts are removed. (ii)
**Fetch GDELT and NYT news for GE and other credit-event names.** The
multi-source hypothesis was tested fairly only on AAPL (GDELT/NYT are AAPL-only)
and partially on GE (the GDELT-GE fetch timed out; Finding 11b ran on EDGAR +
Benzinga); it deserves a clean test where credit news should matter most. (iii)
**Acquire a paid press-release wire feed** to unblock module 08: no free,
separable, historical PR archive exists (Finding 14), so a clean standalone PR
backtest — comparable to 01a via the existing scaffold — requires a paid API.

On the methodological side: (iv) **re-run the intraday modules at institutional
cost.** The frequency wall (Findings 13b, 16) is a function of the 0.15% retail
per-fill assumption; whether any high-frequency signal survives at 1–2 bp per
fill is an open, economically meaningful question. (v) **Broaden the universe
beyond the three hand-picked tickers** (AAPL, GE, SPY). The instrument-routing
thesis — EDGAR risk-off to single names with credit risk, momentum to indices —
should be validated on a survivorship-bias-free cross-section (e.g., S&P 100
constituents), which would also enlarge the EDGAR corpus for (i). (vi) **Evaluate
the agent layer more richly.** The present test (Finding 17) used one stock, one
hard period, monthly decisions, and a uniform flat-start "must-buy" convention
that mismatched default-invested agents such as `agent_edgar`; a fairer
evaluation would vary the instrument, decision cadence, and each agent's default
stance, comparing against its natural algorithmic baseline. Whether LLM reasoning
can ever beat the simple rule-based signal remains the most interesting open
question — but the current evidence across EDGAR sentiment and the agent layer
alike points firmly to *no*.

