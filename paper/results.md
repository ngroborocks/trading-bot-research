# 7. Results (In-Sample)

All results below are in-sample (long-term daily: 1980/1993–2023; intraday: 2020–2023; portfolio:
1993–2023), produced by a single `BacktestEngine` instance with identical parameters (capital
\$100{,}000, commission 0.1\%, slippage 0.05\%, all signals `.shift(1)`'d, no look-ahead). The
2024–2026 hold-out is reserved for Section 8. We report total return, annualised Sharpe, maximum
drawdown, Calmar (annualised return / |max drawdown|), and trade count. Most signals do not beat
buy-and-hold; we report the null and negative outcomes explicitly.

## 7.1 Long-Term Daily Scoreboard

Table 1 reports the best strategy in each signal category on each instrument. The dominant
qualitative result is that **no signal dominates across instruments — the right signal is
instrument-specific** (Finding 10, Master Comparison).

**Table 1. Long-term daily scoreboard (in-sample 1980/1993–2023): best per category.**

| Category | Instrument | Strategy | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|---|---|
| EDGAR risk-off | GE | 01a keyword | 21{,}541.06\% | 0.33 | −57.13\% | 0.16 | 232 |
| EDGAR risk-off | AAPL | 01a keyword | 35{,}785.64\% | 0.45 | −80.08\% | 0.18 | 197 |
| Technical | SPY | 02a 12-1 momentum | 1{,}188.64\% | 0.38 | −33.71\% | 0.26 | 115 |
| Technical | GE | 02a 12-1 momentum | 3{,}685.22\% | 0.19 | −56.88\% | 0.11 | 378 |
| News sentiment | AAPL | (none beat buy & hold) | — | 0.52 | −82.0\% | 0.23 | — |

Three observations follow directly from Table 1 and the full per-instrument comparison
(Findings 03, 10, 11, 15; Master Comparison).

**EDGAR on GE (a stock with real credit events).** The keyword EDGAR signal (01a) cuts GE's
maximum drawdown from buy-and-hold's −85.52\% to **−57.13\%** — a reduction of 28.39 percentage
points — while raising total return from 15{,}366.83\% to 21{,}541.06\% and Sharpe from 0.29 to
0.33 (Finding 03). It is the top EDGAR performer by Calmar (0.16 vs. 0.10 for buy-and-hold).
Momentum (02a) is materially worse on this single-name credit risk (Calmar 0.11, Sharpe 0.19).

**Momentum on SPY (a diversified index).** The 12-1 time-series momentum rule (02a) is **the only
signal in the study to beat buy-and-hold on a risk-adjusted basis on its natural instrument**:
it matches buy-and-hold's Sharpe (0.38) while cutting maximum drawdown from −54.66\% to
**−33.71\%**, lifting Calmar from 0.18 to **0.26** (Finding 10). It does so at a return cost
(1{,}188.64\% vs. 1{,}722\% for buy-and-hold) — it sidesteps the worst of 2000–02 and 2008
without giving up the long-run uptrend. EDGAR is not applicable to SPY (indices file no 8-Ks).

**News sentiment on AAPL (a relentless compounder).** No FinBERT news variant beats buy-and-hold
(Findings 11, 15). On AAPL, buy-and-hold returns 173{,}802\% (Sharpe 0.53, Calmar 0.23); every
news variant sits at a maximum drawdown of ≈ −82.0\%, statistically indistinguishable from
buy-and-hold's −81.8\%, because AAPL's −80\% drawdowns (2000, 2008) were not preceded by a
sustained negative 30-day sentiment reading. Critically, **adding sources monotonically failed
to help**: moving from EDGAR-only FinBERT (132{,}013\% all-3) to a fourth Benzinga source
(module 09) lowered return to 103{,}734\% and Calmar from 0.22 to **0.21** with identical
drawdown (Finding 15). On AAPL — a stock with no credit events — every risk-off signal merely
sacrifices upside (Finding 01).

## 7.2 The EDGAR Convergence Result

The central long-term finding is that **six independent EDGAR text methods converge to the
identical GE maximum drawdown of −57.13\%**, because the edge lives in a filing-frequency-spike
detector, not in sentiment. Table 2 collects every text method run on GE through the same engine.

**Table 2. EDGAR text-method convergence on GE (in-sample).**

| Method | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| 01a keyword | 21{,}541.06\% | 0.33 | −57.13\% | 0.16 | 232 |
| 01c-i FinBERT (fine-tuned) | 20{,}886.36\% | 0.33 | −57.13\% | 0.16 | 231 |
| 01c-ii DistilBERT | 20{,}970.08\% | 0.33 | −57.13\% | 0.16 | 231 |
| 01c-iii Claude (reasoning) | 19{,}056.56\% | 0.32 | −57.13\% | 0.15 | 229 |
| 04 TF-IDF + LogReg | 20{,}886.36\% | 0.33 | −57.13\% | 0.16 | 231 |
| buy & hold | 15{,}366.83\% | 0.29 | −85.52\% | 0.10 | 1 |

Several lines of evidence establish that the frequency detector — a z-score > 1.5 on trailing
filing counts that forces an exit to cash — is the entire edge.

**Trained transformers do not beat keywords (Finding 09).** At n = 136 training filings (40
bearish), 01c-i (fine-tuned FinBERT) and 01c-ii (DistilBERT) both collapse toward the majority
class — DistilBERT predicts 100\% bullish (eval accuracy 0.458, macro-F1 0.210); FinBERT reaches
accuracy 0.472, macro-F1 0.235 but never calls bearish. With DistilBERT's per-filing score pinned
near +0.30, the composite crosses the −0.1 exit threshold *only* when the frequency signal fires —
100\% of its drawdown protection comes from the frequency detector, 0\% from learned sentiment.

**Even LLM reasoning does not beat keywords (Finding 09-update).** With a live Anthropic key,
01c-iii (`claude-sonnet-4-6`, chain-of-thought) scored all 232 AAPL + 361 GE 8-Ks and produced
genuinely differentiated sentiment (GE: 36 bearish / 67 bullish, vs. FinBERT's 4 bearish), yet
came in marginally *below* the keyword baseline: GE Calmar **0.15 vs. 0.16** for 01a, AAPL 0.17
vs. 0.18, at the identical −57.13\% GE drawdown. Its extra bearish calls added noise rather than
catching drawdowns the detector missed.

**The best classifier is not the best trader (Findings 12, 12b).** TF-IDF + LogReg (module 04) is
the strongest classifier of the three ML methods — eval accuracy 0.486, macro-F1 **0.351** — yet
it trades no better than keywords (GE Calmar 0.16, return 20{,}886.36\%, identical −57.13\% DD).
Its accuracy advantage is spurious: the top "bearish" terms are period markers and HTML
boilerplate (`'2008'`, `'nbsp'`, `'160'`), i.e. date leakage, not financial semantics. Expanding
the label set 14× across six credit-history tickers (Finding 12b) did **not** raise the ceiling:
headline accuracy *fell* from 0.486 to 0.344 and macro-F1 from 0.351 to 0.308, and the model
simply traded date leakage for issuer-identity leakage (top features became `'delta'`,
`'edward bastian'`, and American Airlines' SEC CIK `'6201'`). The ceiling is structural, not a
sample-size limitation.

The EDGAR text-method ranking is therefore over-determined:
keyword ≥ Claude ≈ FinBERT(zero-shot/fine-tuned) ≈ DistilBERT ≈ TF-IDF, all bounded by the
frequency detector.

## 7.3 Three Central Results

### 7.3.1 The frequency detector carries the EDGAR edge

This is the synthesis of Section 7.2. Sentiment quality, model architecture, training-set size,
and even LLM reasoning are all irrelevant to GE's drawdown protection; the −57.13\% floor is set
entirely by the filing-frequency-spike detector that every variant shares. Confirmation comes from
the converse experiment (Finding 11b): module 09 on GE, which deliberately *omits* the frequency
detector and uses only multi-source FinBERT sentiment, leaves the **full −85.52\% drawdown
intact** (return 10{,}841\%, Calmar 0.092 — below even buy-and-hold) on the exact stock where
sentiment had its best chance. Removing the detector removes the entire edge.

### 7.3.2 The transaction-cost frequency wall

On 1-minute bars (2020–2023, ≈ 390k regular-trading-hours bars per ticker), trade frequency — not
signal direction, data quality, or source richness — determines intraday viability. At retail
costs of 0.15\% per fill, the cost multiplier $(1 - 0.0015)^N$ dominates. Table 3 reports the
AAPL intraday results with corrected annualisation (`bars_per_year` = 252 × 390 ≈ 98{,}280;
Findings 13b, 16).

**Table 3. AAPL intraday (2020–2023), corrected metrics.**

| Module | Strategy | Trades | Total return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|---|
| buy & hold | hold | 1 | +158.0\% | 0.78 | −33.6\% | 0.80 |
| 06 | daily-news overlay | 46 | +106.6\% | 0.60 | −36.4\% | 0.55 |
| 10 | intraday-precise news | 2{,}098 | −92.2\% | −2.55 | −93.8\% | −0.50 |
| 05 | technicals (VWAP/RSI/MACD/EMA) | 4{,}914 | −99.9\% | −17.5 | −99.9\% | −0.82 |
| 07 | technicals AND news | 4{,}933 | −99.9\% | −17.4 | −99.9\% | −0.82 |

Module 05 (≈ 4{,}914 trades) loses 99.9\% to costs alone: $(1 - 0.0015)^{4914} \approx
e^{-7.4} \approx 0.0006$; a perfect signal traded this often would still be wiped out. Module 06
(46 trades), whose daily-resolution news flips rarely, is the only viable intraday strategy
(+106.6\%, Sharpe 0.60, Calmar 0.55). Module 07 confirms the diagnosis: AND-ing the low-frequency
news filter onto the high-frequency technical signal barely changes trade count (4{,}914 →
4{,}933), inheriting the technical strategy's ruin — **overtrading cannot be fixed by intersecting
with a sparse signal**.

The starkest evidence is module 10 (Finding 16): upgrading module 06 from daily to second-level
Benzinga timestamps, with identical per-trade direction (win rate 0.42 in both cases), drove
trades from 46 to 2{,}098 and return from +106.6\% to **−92.2\%**. **Better-timestamped news data
made intraday performance worse**, because $(1 - 0.0015)^{2098} \approx -96\%$. Module 06's
coarse aggregation was protective, not a limitation. At retail costs, trade frequency dominates
data quality, signal precision, and source richness.

### 7.3.3 Equal-weight diversification wins

The single best risk-adjusted result in the study is a naive equal-weight portfolio of two
instrument-routed standalone signals (Finding 18). Combo 1 combines 02a momentum on SPY with 01a
EDGAR risk-off on GE, 1993–2023.

**Table 4. Combo 1 (02a SPY + 01a GE), in-sample 1993–2023.**

| Allocation | Total return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| 02a (SPY) standalone | 1{,}188.64\% | 0.38 | −33.71\% | 0.26 |
| 01a (GE) standalone | 21{,}541.06\% | 0.33 | −57.13\% | 0.16 |
| equal weight (1/N) | 1{,}109.71\% | 0.36 | **−28.50\%** | **0.29** |
| risk parity | 886.42\% | 0.30 | −44.90\% | 0.17 |
| Kelly | 982.52\% | 0.32 | −37.86\% | 0.21 |

Equal weight reaches **Calmar 0.29 at a −28.50\% maximum drawdown**, beating both standalones
(momentum 0.26, EDGAR 0.16) and cutting drawdown below either. Two uncorrelated signals on
different instruments (index trend + single-name credit risk) combine as portfolio theory
predicts. The 1/N allocator **decisively beats the "optimised" allocators** — risk parity (0.17)
and Kelly (0.21) — consistent with DeMiguel, Garlappi, and Uppal (2009): with noisy trailing
estimates, naive 1/N is hard to beat. Risk parity underperformed here by over-weighting the
lower-volatility momentum sleeve and under-weighting the drawdown-protective EDGAR sleeve when it
mattered most. (A cross-frequency Combo 4, SPY momentum + AAPL intraday news, lifts Sharpe over
momentum alone, 0.53 vs. 0.38, but lands at Calmar 0.45, below its best standalone sleeve — useful
for robustness, not peak return.)

## 7.4 Drawdown Analysis

Because the long-term signals are drawdown reducers rather than alpha generators, the fair test of
their edge is their behaviour in bear markets — which the bull-market hold-out cannot provide
(Section 8). We therefore isolate the three in-sample bear windows (Finding 19b). For each, the
drawdown delta is `strategy_DD − buyhold_DD` on the same ticker (positive = shallower / better);
the combo is benchmarked against a 50/50 GE+SPY buy-and-hold.

**Table 5. Bear-market sub-period drawdown analysis (in-sample).**

| Bear window | Strategy | Total return | Max DD | Buy & hold DD | DD delta (pp) |
|---|---|---|---|---|---|
| Dot-com 2000–2002 | 01a EDGAR (GE) | −31.14\% | −46.25\% | −61.87\% | +15.62 |
| Dot-com 2000–2002 | 02a momentum (SPY) | −6.46\% | −13.18\% | −47.52\% | +34.34 |
| Dot-com 2000–2002 | Combo (equal) | −18.05\% | −28.50\% | −54.08\% | +25.58 |
| GFC 2007-10–2009-06 | 01a EDGAR (GE) | −24.82\% | −27.35\% | −82.70\% | **+55.35** |
| GFC 2007-10–2009-06 | 02a momentum (SPY) | −14.46\% | −15.54\% | −55.19\% | +39.65 |
| GFC 2007-10–2009-06 | Combo (equal) | −18.39\% | −19.80\% | −71.19\% | +51.39 |
| COVID 2020-02–2020-06 | 01a EDGAR (GE) | −15.81\% | −21.79\% | −58.24\% | +36.45 |
| COVID 2020-02–2020-06 | 02a momentum (SPY) | −13.40\% | −33.71\% | −33.72\% | +0.01 |
| COVID 2020-02–2020-06 | Combo (equal) | −14.17\% | −27.68\% | −44.26\% | +16.58 |

The signals reduced crisis drawdowns in every *slow-developing* bear market. The strongest case is
the GFC, where EDGAR cut GE's drawdown by **55.35 percentage points** (−82.70\% → −27.35\%) and
the equal-weight combo landed at −19.80\% against a −71.19\% blended buy-and-hold. The one clear
failure is **momentum in the COVID flash-crash** (drawdown delta +0.01 pp): a 252-day trend signal
is structurally too slow to flip risk-off before a February–March gap-down, so it absorbed the full
SPY drawdown — while EDGAR's filing-driven exits still cushioned GE (+36.45 pp). The signals reduce
drawdown most against grinding bear markets and least against sudden shocks; this sub-period
evidence, not the bull-market hold-out, is the strongest available demonstration of the signals'
core value proposition.
