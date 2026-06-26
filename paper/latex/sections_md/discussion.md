## Section 8. Discussion

Three results recur across the study with enough consistency to be treated as
structural rather than incidental. All three point in the same direction: the
marketed sources of edge — ML sentiment, LLM reasoning, richer and
better-timestamped data, optimized capital allocation — do not beat simple
baselines, and the mechanism in each case is identifiable. We develop the three
in turn, then state the limitations that bound every claim.

### 8.1 Why sentiment loses to frequency on filings, and why classification accuracy is not trading P&L

The EDGAR result is over-determined. Six text-scoring methods — hand-coded
keywords (01a), zero-shot FinBERT (01b), fine-tuned FinBERT (01c-i),
from-scratch DistilBERT (01c-ii), TF-IDF + balanced logistic regression (04),
and `claude-sonnet-4-6` per-filing reasoning (01c-iii) — converge to the
*identical* GE maximum drawdown of −57.1% (from buy-and-hold's −85.5%), with
Calmar 0.16 and Sharpe 0.33 for all but Claude (which is marginally lower at
0.15 / 0.32), and land within ~3% total return of each other
(Findings 03, 08, 09, 12). The convergence is not coincidence: every variant
shares one component, the filing-frequency-spike detector
($f_t = -1$ when the trailing 8-K count's $z$-score exceeds 1.5), and that
component is the entire edge. What the detector captures is *event clustering*.
Corporate credit distress does not arrive as one filing but as a burst —
impairment, going-concern language, auditor change, litigation, restructuring —
and the burst precedes the worst of the price decline. GE's 2015–2019 collapse
produced exactly such bursts; the detector exited on them, and no sentiment
layer was needed to know the filings were bad: there were simply *many* of them.

Sentiment, by contrast, learns spurious artifacts. The fine-tuned transformers
collapse to the majority class at $n = 136$ training filings (eval macro-F1
0.235 for FinBERT, 0.210 for DistilBERT; DistilBERT predicts 100% bullish with
its per-filing score pinned near +0.30), so their composite only crosses the
−0.1 exit threshold when $f_t = -1$ already fires — 100% of their drawdown
protection is the frequency term, 0% is learned sentiment (Finding 09). The
linear TF-IDF model does not collapse and achieves the *best* classification of
any method (eval macro-F1 0.351 vs 0.235 and 0.210), yet its top weighted terms
are period markers and HTML boilerplate — `'2008'`, `'2009'`, `'january'`,
`'nbsp'`, `'160'` (the entity `&#160;`) — so it memorized that 2008-era filings
preceded drops and 2009 filings preceded the recovery. That is date leakage, not
financial semantics, and it cannot generalize (Finding 12). Expanding the
labeled set 14× across six credit-history tickers (2,905 labels vs 208) did not
raise the ceiling; it relocated the artifact, the model learning *issuer
identity* — `'delta'`, `'edward bastian'`, American Airlines' SEC CIK `'6201'` —
rather than what the filings said, while headline accuracy actually *fell*
(0.486 → 0.344) (Finding 12b). Even Claude, which unlike the collapsed models
produced genuinely differentiated bearish calls (18 bearish / 25 bullish on
AAPL, 36 / 67 on GE), traded marginally *worse* than keywords (GE Calmar 0.15 vs
0.16; AAPL 0.17 vs 0.18) because its extra exits added noise rather than catching
drawdowns the frequency detector missed (Finding 09 update). The conclusion holds
zero-shot, fine-tuned, linear, scaled, and via reasoning: no sentiment ceiling
remains to raise, because the frequency detector already captures the
event-clustering signal that distress emits.

A central methodological point is that **the best classifier is not the best
trader**. TF-IDF wins on macro-F1 yet only ties keywords on every trading metric.
Classification accuracy measures agreement with a forward-return label; trading
P&L is determined by whether the few decisions that move equity — the exits
before a crisis — are correct, and those are supplied by the frequency detector
irrespective of the text model's accuracy. Optimizing classification accuracy is
therefore optimizing the wrong objective: a model can be measurably better at
labeling filings and add nothing to the equity curve.

### 8.2 The structural inevitability of the transaction-cost frequency wall

The intraday result is not an empirical accident but an arithmetic certainty. At
retail costs (0.1% commission + 0.05% slippage = 0.15% per fill), terminal
wealth carries a multiplicative drag of $(1 - 0.0015)^N$ in the number of round
trips $N$. This decays geometrically: module 05 (4,914 trades) and module 07
(4,933 trades) lose ~99.9% to costs alone, since
$(0.9985)^{4900} \approx e^{-7.4} \approx 0.0006$ — a *perfect* signal would
still be annihilated (Finding 13b). Only module 06 (46 trades) survives and is
profitable (+106.6%, Sharpe 0.60, Calmar 0.55), because daily-resolution news
flips position rarely and the cost drag is negligible. Frequency, not signal
direction, data quality, or source richness, decides intraday viability.

The wall has a counter-intuitive corollary that the study confirms directly:
**richer, better-timestamped data makes performance worse.** Module 10 replaced
module 06's daily news resolution with Benzinga's second-level timestamps —
strictly more information — and the position flipped 2,098 times instead of 46,
because dense headline flow (~14 items/day) crosses the sentiment threshold
constantly; the cost drag $(0.9985)^{2098}$ wiped it to −92.2% even though the
per-trade win rate was unchanged at 0.42 (Finding 16). Module 06's coarse
aggregation, framed as a data *limitation* during development, was in fact
protective. The mechanism generalizes: better timestamps invite turnover, and
turnover is what the wall punishes. AND-ing a low-frequency filter onto a
high-frequency signal does not help either — module 07's trade count (4,933)
barely moved from module 05's (4,914), because the high-frequency technical flips
dominate the intersection (Finding 13b). One cannot fix overtrading by
intersecting with a sparse signal.

The implication for retail day-trading is unambiguous and, we argue, general:
high-turnover intraday strategies on liquid names are structurally unprofitable
at retail costs, independent of signal skill. The only intraday approaches that
survive are low-turnover ones — buy-and-hold, or sparse event/news overlays. A
practitioner's first-order task is not finding a better signal but throttling
turnover; absent that, no amount of signal quality or data richness clears the
wall. This is the symmetric counterpart, on the cost axis, to the filing result
on the information axis: in both, the unglamorous structural factor dominates the
sophisticated one.

### 8.3 Why naive diversification wins — and why it amplifies edge rather than creating it

Equal-weight (1/N) diversification of the two instrument-routed rule-based
signals — 12-1 momentum on SPY and EDGAR risk-off on GE — produced the best
risk-adjusted result in the study: Combo 1 equal-weight achieved Calmar 0.2948
and max drawdown −28.5%, beating *both* standalones (momentum on SPY 0.2558;
EDGAR on GE 0.1588) and cutting drawdown below either (Finding 18). It also
generalized: out-of-sample its Calmar rose to 1.3334 with the lowest OOS
drawdown of any active strategy, −18.99% (Finding 19). Critically, naive 1/N
*clearly outperform* the optimized allocators — risk parity (0.17) and Kelly (0.21)
— in-sample. This is the DeMiguel, Garlappi and Uppal (2009) result reproduced:
with only noisy trailing 60-day estimates of means and covariances, the
estimation error in an "optimized" weight swamps any in-sample efficiency gain,
and the parameter-free 1/N rule, which estimates nothing, is hard to beat. The
specific failure mode is visible here — risk parity over-weighted the lower-vol
momentum sleeve and under-weighted the drawdown-protective EDGAR sleeve precisely
when the latter mattered, the optimizer chasing the wrong objective with a noisy
input.

The deeper point is *why* the same allocator wins for rule-based signals
(Combo 1) and fails for agents (Combo 3). The all-agents portfolio of five
Claude specialists was negative-Sharpe under every allocator (equal −0.37,
risk-parity −0.51, Kelly −0.08) over GE 2015–2023 (Finding 18). The same 1/N
rule that turned two good signals into the project's best result turned five weak
agents into a weak portfolio — because **diversification amplifies edge but
cannot create it.** Each agent lacked individual edge (every agent and every algo
baseline posted Sharpe $\le 0$ over that hard window; Finding 17), and combining
zero-edge streams yields a zero-edge portfolio, however well-diversified. Combo
1's standalones each carried a genuine drawdown-reduction edge on
*uncorrelated* instruments — index trend and single-name credit risk are nearly
orthogonal sources of return — so equal-weighting combined them as portfolio
theory predicts. The equal-weight allocator is a lever, not a generator: applied
to real, uncorrelated edges it multiplies them; applied to noise it returns
noise. Even the cross-frequency Combo 4 (momentum + intraday news) confirms the
limit from the other side — it lifted Sharpe over momentum alone (0.53 vs 0.38)
but did not beat its best standalone sleeve (Calmar 0.45 vs 06's 0.55):
diversification bought robustness, not a new peak.

### 8.4 Limitations

These conclusions are bounded by data and design constraints that we foreground
rather than minimize.

**Tiny, AAPL-centric EDGAR label set.** The EDGAR sentiment ceiling was
established at $n = 136$ training labels (208 total, only 40 bearish), and the
14× expansion (Finding 12b) still reached only 2,905 labels across six tickers.
We argue the ceiling is structural, not a sample-size artifact, but a corpus
orders of magnitude larger could in principle still surprise us; our claim is
strongest for the data regime we tested.

**AAPL-only news.** GDELT (3,249 docs) and NYT (2,650 docs) were cached for AAPL
only, so the core multi-source hypothesis (Findings 11, 15) was tested on a stock
whose news is persistently positive and which has no credit events — the wrong
stock for a risk-off signal. The GE supplemental (Finding 11b) used only
EDGAR + Benzinga because the GDELT-GE fetch failed; the multi-source question
remains under-tested on a true credit-event stock.

**No out-of-sample crisis.** The 2024-2026 hold-out was a strong bull market
(buy-and-hold Sharpe 1.1–1.4), the least favorable regime for drawdown-reducing
signals: there were no drawdowns to reduce, so the OOS test confirms robustness
but cannot demonstrate edge (Finding 19). We mitigate this with the in-sample
bear sub-period analysis (Finding 19b), which isolates the edge the bull hold-out
could not — EDGAR cut GE's GFC drawdown by 55.35 pp — but those windows are
in-sample, and a genuine out-of-sample bear market remains the decisive missing
test.

**Three hand-picked tickers (survivorship).** AAPL, GE, and SPY were chosen for
their narrative fit — a relentless compounder, a credit-event case, and an index
— not sampled at random. GE was selected *because* it had the 2015–2019 distress
the EDGAR signal targets, which is a form of survivorship/selection bias: the
signal was validated on a stock chosen to make it work. Whether the EDGAR edge
generalizes across a broad credit-risk universe is untested.

**Single-GPU compute.** All transformer training and inference ran on one
4070 Ti (the 5090 masked by a hard rule), which bounded model scale and label
volume. This is a practical, not fundamental, limit, but it shaped what was
feasible.

**Agent evaluation on one stock, period, and cadence.** The Phase C agent results
(Findings 17, 18, Combo 3) rest on a single instrument (GE), a single hard
window (2015–2023), monthly decision cadence (decide-every-21-bars), and a
uniform flat-start "must-buy" convention that mismatched default-invested agents
such as `agent_edgar` (which never chose to go long). The "LLM reasoning does not
beat the rule-based signal" conclusion is therefore suggestive, not definitive; a
fuller evaluation would vary instrument, cadence, and per-agent default stance.

**Module 08 blocked.** The press-release module could not be evaluated — no free,
separable historical PR archive exists (Finding 14) — leaving one primary source
untested as a standalone, though its content is partly captured via 8-K EX-99.1
exhibits.

---

