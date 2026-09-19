# Marketed Sources of Edge Do Not Beat Simple Baselines: A Single-Engine, No-Look-Ahead Comparison of EDGAR Sentiment, Multi-Source News, Intraday Signals, LLM Agents, and Capital Allocation

**Author:** [Author Name Placeholder]

**Date:** June 2026

---

## Abstract

We construct a modular backtesting framework that evaluates 14 single-strategy modules, a six-agent LLM decision layer, and a portfolio-allocation layer through one identical execution engine (initial capital $100,000, 0.1% commission, 0.05% slippage, all signals lagged one bar so no look-ahead is possible, and a strict 2024-onward hold-out untouched during development), permitting like-for-like comparison across SEC EDGAR filings, multi-source news, price technicals, and 1-minute intraday data. Four results follow. First, across six EDGAR text methods — hand-coded keywords, zero-shot and fine-tuned FinBERT, a DistilBERT classifier, TF-IDF with logistic regression, and claude-sonnet-4-6 per-filing reasoning — none beats the keyword baseline; all converge to an identical GE maximum drawdown of −57.1% (versus −85.5% for buy-and-hold) because the edge resides in a filing-frequency-spike detector, not in sentiment, and the best classifier (TF-IDF, macro-F1 0.351) is not the best trader. Second, a transaction-cost frequency wall renders high-turnover intraday strategies structurally unprofitable: a 1-minute technical strategy returns −99.9% over 4,914 trades (already −7.0% at zero cost, so costs amplify an already-unprofitable signal), and upgrading to second-level news timestamps worsened performance (−92.2% over 2,098 trades) by inviting more trading. Third, naive equal-weight diversification of instrument-routed signals is the best-performing configuration found (Calmar 0.29 in-sample, 1.33 out-of-sample), beating risk-parity (0.17) and Kelly (0.21) — though across the ~24 configurations searched this advantage is suggestive rather than data-snooping-robust (White's Reality Check adjusted p ≈ 0.32). Fourth, the LLM agent layer adds no economically meaningful alpha: every agent posts a Sharpe ≤ 0, and only agent_momentum (−0.04) edges its rigid algorithmic counterpart (02a, −0.23) — a difference that, on 5–13 trades per agent, is not statistically distinguishable from zero. The 2024–2026 hold-out was a bull market that cannot test drawdown reduction; we address this with a bear-market sub-period analysis confirming the protective edge, which a pre-registered credit-event universe (drawdown reduced on 7 of 8 names) and a frequency-matched random-signal control further corroborate.

---

## Section 1. Introduction

### 1.1 Motivation

Retail trading platforms and a large surrounding industry of educators, signal vendors, and data resellers market several distinct sources of "edge" to individual investors. Four are especially prominent. First, machine-learning and large-language-model (LLM) sentiment analysis of corporate disclosures is promoted as a way to read SEC filings faster and more insightfully than a human, with pre-trained financial transformers such as FinBERT positioned as turnkey alpha. Second, multi-source news aggregation is sold on the premise that stacking more feeds—global news, newspapers of record, and high-volume newswire aggregators—yields a more robust sentiment signal than any single source. Third, autonomous LLM "agents" are advertised as systems that reason over market state and disclosures and act with judgment a fixed rule cannot encode. Fourth, high-frequency intraday signals derived from minute-level price and timestamped news are presented as a way to capture moves that daily strategies miss.

Each of these claims is plausible in isolation. What is largely absent from the popular and even much of the academic literature is a disciplined, head-to-head comparison: the methods are typically evaluated on different instruments, over different windows, with different cost assumptions and different (often unstated) defenses against look-ahead bias. Under those conditions almost any signal can be made to look attractive, and the reader cannot tell whether an apparent edge reflects the signal, the backtest setup, or the absence of realistic frictions.

### 1.2 The Gap

These candidate sources of edge are rarely compared apples-to-apples through a single, identical execution engine under strict no-look-ahead discipline and against a genuine, untouched hold-out. The requirements for a fair comparison are not exotic—one fixed-parameter backtester, identical commission and slippage on every run, signals lagged so that only information available strictly before the decision is used, and a reserved out-of-sample period the researcher never inspects during development—but they are demanding to maintain across a dozen heterogeneous strategies spanning daily filings, news, price technicals, intraday bars, and capital allocation. When any of these controls is relaxed between strategies, the comparison is no longer fair, and conclusions about which source of edge "wins" become artifacts of inconsistent measurement.

### 1.3 Research Questions

This paper holds the measurement apparatus fixed and asks five questions:

1. **Does ML/LLM sentiment beat simple keyword or filing-frequency signals on SEC filings?** Do learned representations of 8-K language—zero-shot FinBERT, fine-tuned FinBERT, a from-base DistilBERT classifier, and a TF-IDF + logistic-regression model—extract more tradeable information than hand-coded keywords and a filing-frequency-spike detector?
2. **Does multi-source news help?** Does monotonically adding news sources (EDGAR, GDELT, NYT, and Benzinga) improve a sentiment-based strategy, as the source-diversity hypothesis predicts?
3. **Do intraday signals survive realistic transaction costs?** At retail-level costs of 0.1% commission plus 0.05% slippage per fill, do high-frequency intraday technical and news strategies remain viable?
4. **Does naive equal-weight diversification beat optimized allocation?** When standalone strategies are combined into a portfolio, does 1/N allocation outperform risk-parity and Kelly weighting computed from trailing estimates?
5. **Does any of this generalize out-of-sample?** Do the in-sample results survive on a hold-out period reserved from 2024-01 through 2026-05?

### 1.4 Contributions

We make five contributions, each grounded in results from a single backtesting framework.

**A single-engine comparison framework.** We build a modular system of 14 single-strategy modules, an LLM-agent layer, and a portfolio-allocation layer, all routed through one `BacktestEngine` instance with identical parameters (initial capital \$100,000; commission 0.1%; slippage 0.05%; all signals `.shift(1)`'d; data on or after 2024-01-01 raises an error during development). This enforces the fair-backtest and no-look-ahead discipline that the gap above identifies as missing.

**The EDGAR edge is a filing-frequency detector, not sentiment.** Across SEC 8-K filings on General Electric, four different text methods—hand-coded keywords (module 01a), fine-tuned and from-base transformers (module 01c), and TF-IDF + logistic regression (module 04)—converge to the *identical* maximum drawdown of −57.1%, reduced from buy-and-hold's −85.5% (Findings 03, 08, 09, 12). The keyword baseline is best on total return (21,541% versus buy-and-hold's 15,367%), and the model with the best classification macro-F1 (0.351, the TF-IDF model) trades no better than the others. The drawdown protection comes entirely from a shared filing-frequency-spike detector, not from any sentiment model; data scarcity (208 labels, 40 of them bearish) caps what supervised learning can add (Finding 09).

**A transaction-cost frequency wall on intraday trading.** At 0.15% per fill, the cost factor $(0.9985)^N$ dominates intraday performance through the trade count $N$. The high-frequency technical strategies (modules 05 and 07, roughly 4,900 trades) lose about 99.9% to costs alone, while the low-turnover daily-news overlay (module 06, 46 trades) returns +106.6% (Sharpe 0.60) on AAPL over 2020–2023 (Finding 13b). Upgrading to second-level Benzinga timestamps (module 10) made performance *worse*—better-timestamped data invited 2,098 trades and a −92.2% return (Finding 16). Frequency, not signal direction or data quality, decides intraday viability.

**Equal-weight diversification as the best and most robust result.** Combining instrument-routed signals—12-1 momentum on SPY with EDGAR risk-off on GE—under equal weighting yields Calmar 0.29 and maximum drawdown −28.5%, the best risk-adjusted result in the study, beating both standalone sleeves and beating risk-parity (0.17) and Kelly (0.21) allocation (Finding 18), consistent with DeMiguel, Garlappi, and Uppal (2009).

**An honest out-of-sample test, with a bear-market supplement.** The 2024-01 to 2026-05 hold-out was a strong bull market (buy-and-hold Sharpe 1.1–1.4), in which no active strategy beat buy-and-hold and the drawdown-reducing signals had, by construction, no large drawdowns to reduce; nonetheless every in-sample-decent strategy generalized without catastrophic overfit, and the equal-weight portfolio was the most robust (Calmar 0.29 in-sample to 1.33 out-of-sample, lowest out-of-sample drawdown at −19.0%) (Finding 19). Because a bull hold-out cannot test the signals' actual edge, we add a sub-period analysis on three in-sample bear markets, where the EDGAR signal cut GE's GFC drawdown by 55.4 percentage points (−82.7% to −27.4%) and the equal-weight combo reduced drawdown in every slow-developing bear market, failing only against the COVID flash-crash where a 252-day trend signal was structurally too slow to react (Finding 19b).

We also evaluate an LLM-agent layer in which each rule-based signal is replaced by a Claude agent reasoning over the same look-ahead-free state; the layer added no alpha, with every agent posting a Sharpe at or below zero and none beating its algorithmic equivalent over the hard GE 2015–2023 window (Finding 17). Whether LLM reasoning can ever beat the rule-based signals remains the central open question this framework is built to answer.

---

## Section 2. Methodology

### 2.1 The Single-Engine Fair-Test Principle

Every result in this study — each single-strategy module, the LLM-agent layer, and
the portfolio-allocation layer — is produced by one `BacktestEngine` instance with
identical parameters: `initial_capital = 100000`, `commission = 0.001` (0.1% per
fill), and `slippage = 0.0005` (0.05% per fill). These parameters are never altered
between strategy runs, so all comparisons are apples-to-apples. The engine's fill
model applies slippage symmetrically against the trader: an order at price $p$ with
trade direction $d \in \{+1, -1\}$ (buy/sell) executes at

$$
p_{\text{fill}} = p \cdot (1 + d \cdot \text{slippage}),
$$

and commission is then charged on notional, so a buy pays `fill * (1 + commission)`
per share and a sell receives `fill * (1 - commission)`. The combined round-trip
friction is therefore 0.15% per fill (0.1% commission + 0.05% slippage). This
fixed cost structure is the lever behind a principal intraday finding
(Section 3.5; Findings 13b, 16): at 0.15% per fill, the survival factor
$(1 - 0.0015)^N$ decays so fast that trade frequency $N$, not signal quality,
governs intraday viability.

### 2.2 No-Look-Ahead Design

The engine enforces causality structurally. At bar $i$ the strategy function
receives only the slice `data[:i+1]` (`data.iloc[:i+1]`); it can never see future
bars. All technical signals are pre-computed and then `.shift(1)`'d, so a signal
derived from bar $i$ can only act on bar $i+1$. News- and filing-based signals use
only items time-stamped strictly before the decision date — the EDGAR
frequency-spike z-score and FinBERT sentiment at bar $i$ aggregate only documents
published before bar $i$. The portfolio allocators (Section 5) compute weights
from trailing 60-day statistics and `.shift(1)` them as well. No strategy uses
contemporaneous or future information.

### 2.3 Hold-Out Discipline

All data with index date $\geq$ 2024-01-01 is reserved as an out-of-sample test set
and is untouched during development. `data_loader.load()` strips the hold-out by
default, and `BacktestEngine.run()` raises a `ValueError` if it receives any row
from the hold-out period unless `allow_holdout=True` is passed explicitly. This
guard was lifted only in Phase E (out-of-sample evaluation, Finding 19), where the
top daily strategies were re-run as continuous causal backtests and the equity
curves split at 2024-01-01. The hold-out window spans 2024-01-02 to 2026-05-15
(approximately 594–595 trading days).

### 2.4 Metrics

The engine computes the following metrics from the equity curve $E_t$
(`calculate_metrics`, with annual risk-free rate $r_f = 0.04$):

| Metric | Definition |
|---|---|
| Total return | $E_T / E_0 - 1$ |
| Annualised return | $(1 + \text{total return})^{252/n} - 1$, for $n$ bars |
| Sharpe ratio | $\dfrac{\overline{r_t - r_f/252}}{\sigma(r_t - r_f/252)} \cdot \sqrt{252}$ |
| Max drawdown | $\min_t \dfrac{E_t - \max_{s \le t} E_s}{\max_{s \le t} E_s}$ |
| Calmar ratio | $\dfrac{\text{annualised return}}{\lvert \text{max drawdown} \rvert}$ |
| Win rate | fraction of round-trip trade P&L $> 0$ |

where $r_t$ is the per-bar return $E_t / E_{t-1} - 1$. The Sharpe ratio subtracts a
per-bar slice of the risk-free rate ($r_f / 252$) from each return and annualises by
$\sqrt{252}$; the Calmar ratio is annualised return divided by the absolute max
drawdown.

### 2.5 Intraday-Metrics Correction

The engine hard-codes 252 periods per year in its annualisation and Sharpe
calculation, which is correct for daily bars but wrong for 1-minute bars. On minute
data it subtracts a daily-sized risk-free increment from each *minute* return,
making even a $+158.0\%$ buy-and-hold show a negative Sharpe. Per Finding 13b, the
intraday Sharpe and Calmar are therefore recomputed in the runner with
$\text{bars\_per\_year} = 252 \times 390 \approx 98{,}280$ (390 regular-trading-hours
minutes per session). The engine's `total_return` and `max_drawdown` are
scale-free and remain valid as reported; only the risk-adjusted ratios are
recomputed for intraday modules.

### 2.6 Data Sources

| Source | Coverage | Notes |
|---|---|---|
| OHLCV (yfinance) | AAPL, GE, SPY | split-adjusted (`auto_adjust`); max history |
| EDGAR 8-Ks | AAPL 232, GE 361 | exact filing dates, SEC event language |
| GDELT news | 3.2k docs (AAPL) | headline-only; AAPL-only cache |
| NYT news | 2.6k docs (AAPL) | AAPL-only cache |
| Benzinga news | AAPL 14,197, GE 1,416, SPY 39,067 | second-level timestamps (Alpaca News API) |
| 1-minute bars | AAPL, GE, SPY | ~390k RTH bars/ticker, 2020-2023, split-adjusted |

Daily OHLCV histories begin 1962/1980/1993 depending on ticker. The 1-minute bars
required two corrections (Finding 13b): Alpaca returns raw prices by default, so
`Adjustment.ALL` was set to repair AAPL's 4:1 split (which had appeared as a $-75\%$
crash) and GE's reverse split; bars were then localised to tz-naive US/Eastern and
filtered to regular trading hours (09:30-16:00) for session-anchored VWAP. The
GDELT and NYT caches exist for AAPL only, which confines the multi-source news
modules (03, 09) to AAPL on the news side; module 09 on GE was therefore run on
EDGAR + Benzinga only (Finding 11b).

### 2.7 Train/Test Temporal Split and Compute

For the supervised EDGAR text models (module 01c FinBERT/DistilBERT, module 04
TF-IDF+LogReg), 232 AAPL 8-Ks were labelled by forward 30-trading-day return,
bucketed at $\pm 5\%$ into bearish/neutral/bullish; 208 were labelled after dropping
filings without 30 future bars, with distribution 40 bearish / 67 neutral / 101
bullish. To avoid look-ahead in model selection, the split is temporal rather than
random: filings before 2016-01-01 form the training set (136 examples) and 2016-2023
the evaluation set (72 examples). All transformer training and inference ran on a
single NVIDIA RTX 4070 Ti via `CUDA_VISIBLE_DEVICES=1` (cuda:1); the second GPU
was masked off by a hard project rule.

### 2.8 Honest Limitations of the Design

The design choices above prioritise comparability and causal honesty over breadth,
and three limitations follow directly. First, the universe is three hand-picked
tickers (AAPL, GE, SPY), so survivorship and selection effects are not controlled.
Second, the supervised EDGAR label set is small (208 labels, 40 bearish), which caps
what any classifier can learn (Findings 09, 12). Third, the multi-source news
evidence is AAPL-heavy because GDELT/NYT were never fetched for GE, leaving the
"do more sources help on a credit-event stock?" question only partially answered
(Finding 11b). These constraints are carried forward explicitly into the Discussion.

---

## Section 3. Signal Modules

This section describes the design and rationale of each signal module. Every module is backtested through one identical `BacktestEngine` instance (initial capital \$100{,}000, commission 0.1\%, slippage 0.05\%), with all signals `.shift(1)`'d and strategies receiving only `data[:i+1]`. Headline metrics are cited here for orientation; full results appear in the Results section. Modules are grouped by signal family: EDGAR text models, price technicals, multi-source news, press releases, and intraday signals.

### 3.1 EDGAR Filing Signals (Long-Term, Daily)

Five modules read SEC EDGAR 8-K filings and convert them into a daily long/flat position. They differ only in how filing *text* is scored; they share an identical composite and position rule, which is what makes the comparison clean.

For a trading day $t$, each module computes a composite score

$$
\text{composite}_t = s_t + f_t,
$$

where $s_t \in [-1, 1]$ is the trailing-30-day mean text-sentiment score (the only term that differs across modules) and $f_t \in \{-1, 0\}$ is the **filing-frequency-spike** term. The frequency term counts 8-Ks filed in a trailing 30-calendar-day window and compares that count to the ticker's own expanding (shift-by-one) baseline; it fires bearish on a spike:

$$
f_t = \begin{cases} -1 & \text{if } z_t = \dfrac{n_t - \mu_{<t}}{\sigma_{<t}} > 1.5 \\[1ex] 0 & \text{otherwise.} \end{cases}
$$

The position rule is risk-off only: fully invested by default, exit to cash when sentiment plus a spike turns the composite negative:

$$
\text{position}_t = \begin{cases} 0 & \text{if } \text{composite}_t < -0.1 \\ \text{full position} & \text{otherwise.} \end{cases}
$$

This design follows from Finding 01: on AAPL the keyword signal showed near-zero alpha because AAPL almost never files a bearish 8-K, so the module was reframed as a *drawdown reducer* (judged on max drawdown and Calmar, not total return) and validated on GE, which had real credit events in 2015–2019 (a \$22B 2018 goodwill write-down, going-concern language, an SEC investigation).

The five text-scoring variants are:

- **01a — keyword (rule-based baseline).** $s_t$ is the net match count of hand-curated 8-K-specific bearish terms (`going concern`, `material weakness`, `restatement`, `impairment`, `sec investigation`) against bullish event terms (`share repurchase program`, `cash dividend`, `definitive agreement`), normalized to $[-1, 1]$. The keywords are deliberately 8-K event language, not the press-release language ("record revenue") that failed in Finding 01.
- **01b — FinBERT zero-shot.** $s_t$ is `ProsusAI/finbert` sentiment, no fine-tuning. The hypothesis was that learned sentiment would catch nuanced filing language keywords miss (Finding 07).
- **01c-i — FinBERT fine-tuned** and **01c-ii — DistilBERT.** Both trained on 208 AAPL 8-Ks labeled by forward-30-day return (±5% buckets: 40 bearish / 67 neutral / 101 bullish), temporal split train pre-2016 ($n=136$) / eval 2016–2023 ($n=72$).
- **04 — TF-IDF + balanced LogReg.** A linear classifier (5000 features, 1–2 grams, `class_weight='balanced'`) on the same labels and split — the "custom ML" path deferred in Finding 02.

**The central EDGAR result (Findings 03, 08, 09, 12).** The five text methods converge to the *identical* GE max drawdown of **−57.1%** (from buy-and-hold's −85.5%), with Calmar 0.16 and Sharpe 0.33, and within ~3% total return of each other (01a keyword 21,541%; 01c-i FinBERT 20,886%; 01c-ii DistilBERT 20,970%; 04 TF-IDF 20,886%). The keyword baseline 01a is best on return. The reason they converge is that **the edge lives in the shared frequency-spike detector, not in sentiment**: the fine-tuned and from-scratch transformers collapse to the majority class at $n=136$ (eval macro-F1 0.235 and 0.210; DistilBERT predicts 100% bullish, its score pinned near +0.30), so their composite only crosses the −0.1 exit threshold when $f_t = -1$ fires — meaning essentially 100% of the GE drawdown protection is the frequency term. Critically, the *best* classifier does not trade *best*: TF-IDF achieves the highest eval macro-F1 (0.351) but trades no better than keywords, and inspection of its top weighted terms shows it latched onto period markers and HTML boilerplate (`'2008'`, `'2009'`, `'nbsp'`, `'160'`) — date leakage, not financial semantics. The EDGAR thesis is therefore over-determined: better text models and better classification accuracy do not buy better risk-adjusted returns once the frequency detector is present. A direct ablation of 01a confirms this on the keyword module itself (Finding 21): the frequency term alone reproduces the full −57.1% GE drawdown, while keyword sentiment alone reaches only −63.0% — frequency sets the drawdown floor, and sentiment adds return (26,235%) but weaker protection.

A sixth variant, **01c-iii — Claude per-filing reasoning** (`claude-sonnet-4-6`), reasons zero-shot over filing language and needs no training data, sidestepping the label-scarcity ceiling that caps 01c-i/ii/04. With a live key it scored all AAPL and GE 8-Ks and produced genuinely differentiated sentiment, yet still traded marginally *below* the keyword baseline at the identical −57.1% GE drawdown (full results in Section 6.2; Finding 09 update).

### 3.2 Price Technicals (Long-Term, Daily)

Three rule-based technical modules test whether price alone captures what filings miss (Finding 10). All use the same full/flat position convention as 01a.

- **02a — 12-1 time-series momentum.** Long when $\text{Close}_{t-21}/\text{Close}_{t-252} - 1 > 0$, else cash. The 252/21 window is the Jegadeesh-Titman / Moskowitz-Ooi-Pedersen standard; the 21-day skip avoids short-term reversal in the most recent month.
- **02b — z-score mean reversion.** Enter long when $(\text{Close} - \text{SMA}_{20})/\text{STD}_{20} < -1$, exit when $> +1$ (standard 20-day Bollinger band).
- **02c — ADX(14) trend filter.** Long when $\text{ADX} > 25$ and $+\text{DI} > -\text{DI}$, else cash (Wilder's own trending cutoff).

**Result:** 02a momentum is the only signal in the study to beat buy-and-hold on a *risk-adjusted* basis on its natural instrument — on SPY it matches buy-and-hold's Sharpe (0.38) while cutting max drawdown from −54.7% to **−33.7%**, giving Calmar **0.26 vs 0.18**. Both negative results are genuine: 02b mean reversion fails on trending equities (it buys falling knives in downtrends — Sharpe 0.0633 on AAPL, −0.0001 on SPY, 351–710 trades of churn), and 02c ADX trims drawdown only at punishing return cost (SPY total return −0.6%, Sharpe −0.6983). Combined with the EDGAR result, this establishes the project's instrument-routing thesis: EDGAR risk-off belongs on single names with credit risk (on GE, 01a's Sharpe 0.33 beats 02a's 0.19), momentum belongs on broad indices that file no 8-Ks.

### 3.3 Multi-Source News Sentiment (Long-Term, Daily)

Modules 03 and 09 aggregate news from multiple sources to test whether source diversity improves robustness (Findings 11, 15, 11b). Both score each document with FinBERT (the right tool here, since FinBERT was pretrained on financial news — GDELT/NYT's native domain), using per-document score $= P(\text{pos}) - P(\text{neg})$, daily signal = trailing-30-day mean across sources, risk-off when the mean $< -0.1$. The EDGAR frequency-spike detector is deliberately *omitted*: a spike in news *volume* is not inherently bearish (product launches make news too).

- **03 — EDGAR + GDELT + NYT** (AAPL only; GDELT/NYT cached for AAPL).
- **09 — 03 + Benzinga** (14,197 AAPL items via the Alpaca News API).

**Result — a clean null.** On AAPL every news variant sits at −82.0% max drawdown, indistinguishable from buy-and-hold's −81.8%; adding sources moved performance the *wrong* way (3-source 03: 132,013% return, Calmar 0.22; 4-source 09: 103,734%, Calmar 0.21). Finding 04's "more sources improve robustness" hypothesis is not supported. The mechanism is confirmed on GE (Finding 11b): without the frequency detector, module 09's pure-sentiment signal leaves GE's full **−85.5%** drawdown intact and underperforms even buy-and-hold (10,841% vs 15,367%), while keyword 01a — which keeps the frequency term — cuts it to −57.1%. This is direct evidence that the GE protection is the frequency detector, not sentiment, on the very stock where sentiment had its best shot.

### 3.4 Press Releases (Long-Term) — Blocked

**Module 08** was intended to test press releases as a separate primary source. It is blocked: there is no free, separable historical PR archive (Finding 14). Company IR pages expose only recent items and are JS-rendered; PR Newswire / Business Wire historical archives are paid; Benzinga aggregates wire content but does not tag the originating wire, so press releases cannot be isolated. Moreover, PR *content* is already captured here — 8-K EX-99.1 exhibits are press releases, read by 01a/04. We do not fabricate a result: 08 is a scaffold mirroring 01a that runs immediately if a PR parquet is supplied.

### 3.5 Intraday Signals (1-Minute Bars)

Four modules trade 1-minute bars (AAPL/GE/SPY, 2020–2023, split-adjusted, ~390k RTH bars each), exposing a second principal finding (Findings 13b, 16).

- **05 — technicals.** Long when EMA(9) > EMA(21) **and** MACD > signal **and** Close > session-anchored VWAP **and** RSI(14) < 70, else flat.
- **06 — daily-news overlay.** The module 03 daily news signal sampled at minute frequency.
- **07 — combined.** Module 05 technicals AND-ed with the module 06 news filter.
- **10 — timestamped Benzinga news.** Trailing-4-hour FinBERT sentiment using Benzinga's second-level timestamps — true intraday-precise news reaction.

**The transaction-cost frequency wall.** At retail costs (0.1% commission + 0.05% slippage = 0.15% per fill), trade *frequency*, not signal direction, decides intraday viability, because cost drag compounds as $(0.9985)^N$. Module 05 (4,914 trades) and 07 (4,933 trades) lose ~99.9% to costs alone ($(0.9985)^{4900} \approx e^{-7.4}$) — a perfect signal would still be wiped out. Module 10 (2,098 trades) loses −92.2%. Only module 06 (46 trades) survives and is profitable (+106.6%, Sharpe 0.60, Calmar 0.55), trailing buy-and-hold (+158%) only slightly. Two implications follow. AND-ing a low-frequency filter onto a high-frequency signal does not fix overtrading (07's trade count barely changed from 05's). And upgrading to better-timestamped data made performance *worse*: module 10's second-level precision invited 45× more trades than module 06's daily resolution, so 06's apparent coarseness was in fact protective. At retail costs, frequency dominates signal quality, data quality, and source richness — retail-cost intraday day-trading of liquid names is a structural loser for any high-turnover signal.

---

## Section 4. The LLM Agent Layer

### 4.1 Motivation

Sections 3 established that, on filings, neither learned sentiment nor
trained classifiers improve on a hand-coded keyword baseline (Findings 08, 09,
12), and that the EDGAR drawdown-protection edge is owned entirely by a
filing-frequency-spike detector rather than by any text model. A natural next
question is whether the limitation is the *model class* rather than the *task*: a
fixed rule applies the same logic in every regime, whereas a large language model
can, in principle, read the same inputs and reason adaptively. This section
specifies and evaluates an agent layer in which each rule-based signal is
replaced by a Claude agent that sees the same look-ahead-free state and decides
whether to hold the position. The question is deliberately narrow: *does LLM
reasoning beat the rule-based signal it replaces, on the identical engine?*

### 4.2 Agent architecture

The layer is built on a single `Agent` abstraction (`modules/agents/base_agent.py`).
An agent pairs a static system prompt (its role and mandate) with a per-decision
user message containing the market state it may see. It calls `claude-sonnet-4-6`
with chain-of-thought prompting, requesting step-by-step deliberation followed by
a single JSON object
`{"action": "buy|sell|hold", "confidence": 0..1, "reasoning": "..."}`. Because the
system prompt is identical across all decisions for a given agent, it is sent with
`cache_control: ephemeral`, so the static role is served from prompt cache and
only the per-bar market state is billed at the full input rate. Every decision is
logged as a `Decision(date, action, confidence, reasoning)` record, giving a
complete, auditable trail of what each agent saw and why it acted.

Agents are connected to the backtester through the `agent_strategy()` adapter,
which wraps an agent as a `BacktestEngine` strategy function. This preserves the
fair-backtest principle of Section 2: agents run on exactly the same engine
instance, capital ($100k), commission (0.1%) and slippage (0.05%) as every
algorithmic strategy in the study.

**Cost-bounding.** A Claude call on every daily bar over a multi-decade history
would require roughly 7,500 calls per agent, which is prohibitive in both cost
and latency. Instead each agent *decides* only every `decide_every = 21` bars
(approximately monthly on daily data) and holds its last action between
decisions. Over the GE 2015–2023 evaluation window this yields about 106
decisions per agent — roughly 635 Claude calls across the six agents — rather
than the ~7,500 per agent that per-bar decisions would demand. The cadence is a
cost/responsiveness trade-off and is held fixed across all agents for fairness.

**Look-ahead-free state functions.** Each agent has a `state_fn(history, idx)`
that summarizes only data through bar `idx`, mirroring the no-look-ahead
discipline of Section 2. The price-state summarizer reports multi-horizon returns
(1m/6m/12m), moving-average posture (price vs. MA50, MA50 vs. MA200) and trailing
volatility; the EDGAR state adds 90-day filing counts and keyword sentiment from
filings strictly before the decision date; the news state adds trailing 30-day
multi-source FinBERT sentiment.

**The six specialists** (`modules/agents/agents.py`) each receive a tailored
system prompt and state function: `agent_edgar` (credit-event analyst over filing
activity and keyword sentiment), `agent_momentum` (trend-follower over
multi-horizon returns and MA posture), `agent_news` (multi-source sentiment
trader), `agent_press` (corporate-communications analyst; data source blocked, so
it falls back to price state), `agent_intraday` (technical trader on a daily
proxy) and `agent_meta`, the portfolio chief, which sees the latest action and
confidence of the five specialists and issues the final position.

### 4.3 Experimental design

Each agent is compared against its algorithmic equivalent on the identical
window and engine: `agent_edgar` vs. module 01a, `agent_momentum` vs. module
02a, `agent_news` vs. module 09, `agent_press` vs. module 08, and
`agent_intraday` vs. module 05, with the meta-agent compared against any single
strategy. The evaluation runs on **GE over 2015-01-02 to 2023-12-29** (2,264
bars), a deliberately hard regime spanning GE's 2015–2019 collapse, the COVID
shock and the subsequent recovery — the same single-name credit-event setting in
which the EDGAR signal showed its strongest in-sample edge (Finding 03).

One convention is imposed uniformly: every agent *starts flat* and must actively
emit "buy" to take a position; "sell" returns to cash and "hold" retains the
prior position. This flat-start "must-buy" rule makes all agents comparable, but,
as discussed in Section 4.5, it is mismatched to signals that are natively
default-invested risk-off rules. All figures below are taken directly from
`results/phase_c.json`.

### 4.4 Results (Finding 17 UPDATE)

Table 4.1 reports each agent's performance over the GE 2015–2023 window, with
the algorithmic equivalent's Sharpe and Calmar shown for the two agents that
have a directly runnable counterpart on this window. (The 01a and 02a reference
figures here are for the 2015–2023 sub-window and therefore differ from the
full-history figures reported in Section 6.)

**Table 4.1 — Agent performance, GE 2015-01-02 to 2023-12-29 (Finding 17 UPDATE).**

| Agent | Total return | Sharpe | Max DD | Calmar | Trades | Algo equivalent (Sharpe / Calmar) |
|---|---|---|---|---|---|---|
| agent_edgar    | 0.0%   | 0.0000  | 0.00%   | n/a (all-cash) | 0  | 01a (−0.0168 / 0.0519) |
| agent_momentum | 27.1%  | −0.0395 | −28.78% | 0.094  | 13 | 02a (−0.2256 / −0.0121) |
| agent_news     | 2.81%  | −0.4480 | −26.90% | 0.0115 | 5  | — |
| agent_press    | 31.36% | −0.0156 | −33.05% | 0.0933 | 7  | — (no PR data; price fallback) |
| agent_intraday | −8.46% | −0.5216 | −28.02% | −0.035 | 6  | — (daily proxy) |
| agent_meta     | 22.84% | −0.0923 | −30.84% | 0.0751 | 9  | — |

For reference on the same window, GE buy-and-hold returned −2.38% (Sharpe
0.0278, max drawdown −78.50%); the 01a EDGAR algorithm returned 23.93% (Sharpe
−0.0168, max drawdown −46.55%, 76 trades; 2015-2023-window figures, distinct from the full-history 01a results in Section 6); and the 02a momentum algorithm
returned −4.69% (Sharpe −0.2256, max drawdown −44.14%, 37 trades).

### 4.5 Interpretation

**No agent beats its algorithmic equivalent, and every Sharpe is at or below
zero.** Across all six agents and both runnable algorithmic baselines, no
strategy posts a positive Sharpe ratio over this hard GE window. The LLM
reasoning layer unlocked no alpha: replacing a rule with a Claude agent that
reads the same inputs did not produce a positive risk-adjusted return where the
rule could not. This is consistent with, and extends, the project's recurring
result that no ML or LLM construct improves on the simple keyword-plus-frequency
baseline (Findings 09, 12, 12b).

**The one relative bright spot is agent_momentum.** Its Sharpe of −0.0395
modestly exceeds the rigid 12-1 momentum algorithm's −0.2256 (and its Calmar of
0.094 exceeds 02a's −0.0121). The LLM appears to have been more adaptive than a
fixed 252/21-day lookback during GE's regime shifts, flipping risk-off more
opportunely than a hard-coded window allows. This is the only case in which the
agent's flexibility translated into a better number than its rule — and even
here the result remains a negative Sharpe.

**agent_edgar was over-cautious to the point of never investing.** It produced a
0.0% return with zero trades: asked to actively choose "buy", it treated
distressed-GE as uninvestable throughout 2015–2023 and stayed in cash for the
entire window. This avoided GE's decline (the all-cash 0.00% drawdown is an
artifact, not skill) but also forwent the recovery. Its Calmar is undefined
because it never took risk. The behaviour is best read as excessive caution
*induced by the flat-start convention*: the 01a algorithm it is compared against
is natively default-invested and exits only on distress, whereas the agent was
required to affirmatively buy into a stock its own mandate flagged as
credit-impaired.

**The meta-agent did not improve on the best single agent.** agent_meta's Sharpe
(−0.0923) and Calmar (0.0751) sit in the middle of the specialist pack, below
agent_momentum and agent_press. Combining the specialists' confidence-weighted
votes produced no synthesis benefit on this window; aggregating weak, correlated
single-stock signals did not manufacture an edge they individually lacked — a
result reinforced at the portfolio level in Finding 18, where an all-agents
allocation is negative-Sharpe under every weighting scheme.

### 4.6 Limitations

The agent results are the most constrained in the study, and we state their
limits plainly. (1) **Single stock, single regime.** The evaluation is GE over
2015–2023 only; one instrument and one hard period support not a general claim
about LLM trading agents, only the specific claim that they did not beat their
rules here. (2) **Monthly decision cadence.** The `decide_every = 21` cost-bound
means each agent re-decides roughly monthly and is, by construction, slow to
react within a month — adequate for the slow-developing GE collapse but a material
constraint that was held fixed rather than tuned. (3) **The flat-start "must-buy"
convention is mismatched to default-invested agents.** It is uniform and
therefore fair across agents, but it disadvantages a risk-off rule like edgar,
whose natural stance is "invested unless distressed"; agent_edgar's all-cash
outcome is partly an artifact of this convention rather than a pure reasoning
failure. (4) **Two agents run degraded.** agent_press has no press-release data
(Finding 14) and falls back to price state, and agent_intraday runs on a daily
proxy rather than intraday bars; their numbers are scaffold behaviour, not tests
of those data sources. A fuller evaluation would vary the instrument, the
decision cadence and the per-agent default stance, and supply the blocked data.
Net of these caveats, the layer's contribution is a clean negative: on the one
credit-event stock where the underlying signal is strongest, an LLM reasoning
layer added no alpha over the rule it replaced.

---

## Section 5. Capital Allocation

The single-strategy results (Sections 3-4) establish a routing rule rather than a
winner: no signal dominates across instruments, because the EDGAR risk-off signal
catches single-name credit events while time-series momentum captures index trend
(Findings 09, 10, 18). This section asks whether *combining* instrument-routed
signals into a portfolio improves the risk-adjusted result over any standalone
sleeve, and which capital-allocation rule does so best. The principal finding is that
naive equal-weight diversification produces the best in-sample risk-adjusted
performance in the entire study (Finding 18), and that the two "optimized"
allocators we test are beaten by it.

### 5.1 Method: a portfolio of strategies

We treat each strategy as a *sleeve* whose output is a daily return stream rather
than a set of positions. Every sleeve is the standalone strategy of Sections 3-4
run, unmodified, through the identical locked `BacktestEngine` (capital $100{,}000,
commission 0.1%, slippage 0.05%, signals `.shift(1)`); we take the resulting
equity curve and convert it to daily returns. This composes the existing modules
without altering any of them: the portfolio is a weighted sum of return streams
each generated by the same engine under the same costs.

Let $r_{i,t}$ be the daily return of sleeve $i$ on day $t$, and let $w_{i,t}$ be
its portfolio weight. The portfolio return is

$$ r_{p,t} = \sum_{i=1}^{N} w_{i,t}\, r_{i,t}, \qquad \sum_{i=1}^{N} w_{i,t} = 1. $$

Weights are recomputed daily (daily rebalancing) from **trailing 60-day** sleeve
statistics, with a `shift(1)` so that the weight applied on day $t$ uses only
information available through day $t-1$. This is the no-look-ahead discipline of
Section 2 carried into the allocator: a weight can never depend on a return it is
about to earn. Before the 60-day trailing window has filled, each allocator falls
back to equal weight.

We compare three allocators.

**Equal weight (1/N).** The naive benchmark; every sleeve carries the same weight
regardless of its trailing statistics:

$$ w_{i,t} = \frac{1}{N}. $$

**Risk parity.** Each sleeve is weighted inversely to its trailing 60-day return
volatility $\hat{\sigma}_{i,t}$, equalising each sleeve's risk contribution:

$$ w_{i,t} = \frac{1/\hat{\sigma}_{i,t}}{\sum_{j=1}^{N} 1/\hat{\sigma}_{j,t}}, \qquad \hat{\sigma}_{i,t} = \operatorname{std}\big(r_{i,\,t-60:\,t-1}\big). $$

**Kelly.** Each sleeve is weighted in proportion to its trailing 60-day estimated
mean over variance, the long-only Kelly fraction, clipped at zero (no short bets)
and renormalised:

$$ w_{i,t} = \frac{\max\!\big(\hat{\mu}_{i,t}/\hat{\sigma}_{i,t}^{2},\,0\big)}{\sum_{j=1}^{N}\max\!\big(\hat{\mu}_{j,t}/\hat{\sigma}_{j,t}^{2},\,0\big)}, \qquad \hat{\mu}_{i,t} = \operatorname{mean}\big(r_{i,\,t-60:\,t-1}\big). $$

All three allocators consume only trailing, shifted statistics; the only
difference between them is how much they trust those noisy trailing estimates.
Equal weight ignores them entirely; risk parity uses the variance estimate; Kelly
uses both the mean and the variance estimate, the noisiest object of the three.

### 5.2 Combo 1: instrument-routed long-term diversification (1993-2023)

Combo 1 combines the two best instrument-routed long-term sleeves: 02a 12-1
momentum on SPY (the index trend sleeve) and 01a EDGAR keyword risk-off on GE (the
single-name credit-risk sleeve), over the full in-sample window 1993-01-29 to
2023-12-29 (7{,}786 trading days).

| Allocation | Total return | Sharpe | Max drawdown | Calmar |
|---|---|---|---|---|
| 02a momentum (SPY), standalone | 1,189% | 0.38 | −33.7% | 0.26 |
| 01a EDGAR (GE), standalone | 21,541% | 0.33 | −57.1% | 0.16 |
| **Equal weight (1/N)** | **1,109.71%** | **0.3613** | **−28.5%** | **0.2948** |
| Risk parity | 886.42% | 0.3004 | −44.9% | 0.1713 |
| Kelly | 982.52% | 0.3233 | −37.9% | 0.2117 |

The equal-weight portfolio achieves a Calmar ratio of 0.2948 and a maximum
drawdown of −28.5%, both better than *either* standalone sleeve: it beats 02a
momentum on SPY (Calmar 0.26, drawdown −33.7%) and 01a EDGAR on GE (Calmar 0.16,
drawdown −57.1%) on a risk-adjusted basis, and its drawdown is shallower than both.
This is the best risk-adjusted result in the study (Finding 18). The two sleeves
trade on different instruments and respond to different risks — index trend versus
single-name credit events — so they are close to uncorrelated, and the equal-weight
combination realises the drawdown reduction that portfolio theory predicts for
uncorrelated return streams. Note the equal-weight portfolio's total return
(1,109.71%) sits slightly below the SPY momentum sleeve's 1,189% and far below the
GE EDGAR sleeve's 21,541%: diversification here buys drawdown control and Calmar,
not peak return.

Critically, the naive 1/N allocator (Calmar 0.2948) clearly outperforms both
"optimized" allocators: risk parity reaches only 0.1713 and Kelly only 0.2117. The
mechanism is specific and instructive: risk parity over-weighted the lower-volatility
momentum sleeve and under-weighted the drawdown-protective EDGAR sleeve precisely
when the EDGAR sleeve's protection mattered, so it inherited a deeper −44.9%
drawdown than equal weight's −28.5% (Finding 18). The allocator that "managed
risk" using trailing volatility ended up with materially more of it.

### 5.3 Combo 4: cross-frequency long-term plus day-trading (2020-2023)

Combo 4 tests whether diversification across *frequencies* helps, combining the
best long-term sleeve (02a momentum on SPY) with the best day-trading sleeve (06
intraday daily-news overlay on AAPL, the only intraday strategy to survive the
transaction-cost frequency wall of Section 3). The intraday equity curve is
resampled to daily resolution so both streams share a daily index, over
2020-01-02 to 2023-12-29 (1{,}006 days). (The standalone 06 row below uses the
daily-resampled equity curve, hence 105% / −35.6% versus the native-minute
106.6% / −36.4% reported in Sections 3 and 6.)

| Allocation | Total return | Sharpe | Max drawdown | Calmar |
|---|---|---|---|---|
| 02a momentum (SPY), standalone | 1,189% | 0.38 | −33.7% | 0.26 |
| 06 intraday news (AAPL), standalone | 105% | 0.59 | −35.6% | 0.55 |
| Equal weight | 73.35% | 0.5261 | −32.6% | 0.4538 |
| Risk parity | 69.99% | 0.5307 | −32.6% | 0.4366 |
| Kelly | 76.90% | 0.5438 | −32.6% | 0.4718 |

Here the three allocators are nearly indistinguishable — equal-weight Calmar
0.4538, Kelly 0.4718, all within 0.03 — and all three land *below* the standalone
day-trading sleeve's Calmar of 0.55 (Finding 18). Cross-frequency diversification
lifts Sharpe above the momentum sleeve alone (0.5261 equal-weight versus 0.38) and
caps drawdown at −32.6%, so it improves robustness, but over this window it does
not beat its best component. The collapse of the allocators onto each other is
itself informative: when the two sleeves have similar volatility and similar
trailing means, there is little for a variance- or mean-based allocator to
exploit, and the choice of allocation rule stops mattering.

### 5.4 Combo 3: all agents — diversification cannot manufacture edge (2015-2023)

Combo 3 combines the five specialist LLM agents of Section 4 into one portfolio,
over the deliberately hard GE 2015-2023 window (2{,}264 days).

| Allocation | Total return | Sharpe | Max drawdown | Calmar |
|---|---|---|---|---|
| Equal weight | 11.66% | −0.3734 | −22.4% | 0.0552 |
| Risk parity | −9.18% | −0.5096 | −30.1% | −0.0354 |
| Kelly | 24.36% | −0.0818 | −29.8% | 0.0825 |
| Meta-agent (solo, reference) | 22.84% | −0.0924 | −30.8% | 0.0751 |

Every allocator produces a **negative Sharpe ratio** (equal −0.3734, risk parity
−0.5096, Kelly −0.0818). The contrast with Combo 1 is the cleanest statement of
the diversification principle available in the study: the *same* equal-weight
allocator that turned two genuinely edged rule-based sleeves into the project's
best result (Combo 1, Calmar 0.2948) turns five agents with no individual edge
into a negative-Sharpe portfolio. The agents post Sharpe $\le 0$ as standalones
(Finding 17), so there is no edge to combine. Equal weight's comparatively
shallow −22.4% drawdown is not skill: it is an artifact of the `agent_edgar`
sleeve sitting in cash for the window, which lowers exposure rather than adding
return (Finding 18). **Diversification amplifies edge; it cannot create it.**

### 5.5 Combo 2: blocked

Combo 2 would have added a press-release sleeve (module_08) to the long-term
combination. It remains blocked: there is no free separable historical
press-release archive — investor-relations pages expose only recent items, wire
services (PR Newswire, Business Wire) charge for historical access, and the
Benzinga aggregation does not tag the originating wire (Finding 14). We do not
fabricate a result; the sleeve scaffold is in place and runs the moment a press
parquet is supplied.

### 5.6 Why 1/N beats optimized allocation

The Combo 1 result — naive 1/N beating both risk parity and Kelly — is a textbook
instance of the estimation-error problem identified by DeMiguel, Garlappi and
Uppal (2009), who show across many empirical datasets that the equal-weight rule
is rarely beaten out-of-sample by mean-variance and related "optimal" policies,
because the gains from optimisation are swamped by the error in estimating the
inputs the optimiser depends on. The same logic applies sleeve-by-sleeve here.
Equal weight needs no estimate at all and so has no estimation error. Risk parity
needs a volatility estimate, and Kelly needs both a mean and a variance estimate —
and the trailing-60-day mean in particular is a notoriously noisy quantity. When
those estimates are wrong, the optimiser confidently tilts the portfolio in the
wrong direction, which is exactly what happened in Combo 1: risk parity's
trailing-volatility tilt loaded the momentum sleeve and starved the EDGAR sleeve
right before the EDGAR sleeve's drawdown protection was needed, delivering a
−44.9% drawdown against equal weight's −28.5%. Kelly, which leans on the still
noisier mean estimate, lands between the two (Calmar 0.2117). Combo 4 shows the
flip side: when sleeves are similar enough that the trailing estimates carry
little discriminating information, all three allocators converge (Calmar 0.4366
to 0.4718) and the estimation-error penalty has nothing to bite on. The practical
conclusion for this study is that, with only the short, noisy trailing windows a
look-ahead-free backtest permits, the robustness of 1/N dominates the fragility of
optimisation — and the burden of any future optimised allocator is to beat a
benchmark that requires estimating nothing.

---

## Section 6. Results (In-Sample)

All results below are in-sample (long-term daily: 1980/1993–2023; intraday: 2020–2023; portfolio:
1993–2023), produced by a single `BacktestEngine` instance with identical parameters (capital
\$100{,}000, commission 0.1\%, slippage 0.05\%, all signals `.shift(1)`'d, no look-ahead). The
2024–2026 hold-out is reserved for Section 7. We report total return, annualised Sharpe, maximum
drawdown, Calmar (annualised return / |max drawdown|), and trade count. Most signals do not beat
buy-and-hold; we report the null and negative outcomes explicitly.

### 6.1 Long-Term Daily Scoreboard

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
to help**: moving from the 3-source FinBERT stack (132{,}013\%, all-3) to a fourth Benzinga source
(module 09) lowered return to 103{,}734\% and Calmar from 0.22 to **0.21** with identical
drawdown (Finding 15). On AAPL — a stock with no credit events — every risk-off signal merely
sacrifices upside (Finding 01).

### 6.2 The EDGAR Convergence Result

The central long-term finding is that **six independent EDGAR text methods converge to the
identical GE maximum drawdown of −57.13\%**, because the edge lives in a filing-frequency-spike
detector, not in sentiment. Table 2 collects the text methods run on GE through the same engine
(zero-shot FinBERT, also at −57\%, is reported in Finding 08 and omitted from the table for space).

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

### 6.3 Three Central Results

#### 6.3.1 The frequency detector carries the EDGAR edge

This is the synthesis of Section 6.2. Sentiment quality, model architecture, training-set size,
and even LLM reasoning are all irrelevant to GE's drawdown protection; the −57.13\% floor is set
entirely by the filing-frequency-spike detector that every variant shares. Confirmation comes from
the converse experiment (Finding 11b): module 09 on GE, which deliberately *omits* the frequency
detector and uses only multi-source FinBERT sentiment, leaves the **full −85.52\% drawdown
intact** (return 10{,}841\%, Calmar 0.092 — below even buy-and-hold) on the exact stock where
sentiment had its best chance. Removing the detector removes the entire edge.

#### 6.3.2 The transaction-cost frequency wall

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

The clearest evidence is module 10 (Finding 16): upgrading module 06 from daily to second-level
Benzinga timestamps, with identical per-trade direction (win rate 0.42 in both cases), drove
trades from 46 to 2{,}098 and return from +106.6\% to **−92.2\%**. **Better-timestamped news data
made intraday performance worse**, because $(1 - 0.0015)^{2098} \approx -96\%$. Module 06's
coarse aggregation was protective, not a limitation. At retail costs, trade frequency dominates
data quality, signal precision, and source richness.

#### 6.3.3 Equal-weight diversification wins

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
predicts. The 1/N allocator **clearly outperforms the "optimised" allocators** — risk parity (0.17)
and Kelly (0.21) — consistent with DeMiguel, Garlappi, and Uppal (2009): with noisy trailing
estimates, naive 1/N is hard to beat. Risk parity underperformed here by over-weighting the
lower-volatility momentum sleeve and under-weighting the drawdown-protective EDGAR sleeve when it
mattered most. (A cross-frequency Combo 4, SPY momentum + AAPL intraday news, lifts Sharpe over
momentum alone, 0.53 vs. 0.38, but lands at Calmar 0.45, below its best standalone sleeve — useful
for robustness, not peak return.)

### 6.4 Drawdown Analysis

Because the long-term signals are drawdown reducers rather than alpha generators, the fair test of
their edge is their behaviour in bear markets — which the bull-market hold-out cannot provide
(Section 7). The full bear-market sub-period analysis (three in-sample crises × EDGAR / momentum /
combo, Finding 19b) is reported in Section 7.4 to keep it adjacent to the out-of-sample test it
supplements. In brief, the signals reduced crisis drawdowns in every *slow-developing* bear
market — the strongest case being the GFC, where the EDGAR signal cut GE's drawdown by **55.35
percentage points** (−82.70\% → −27.35\%) and the equal-weight combo landed at −19.80\% against a
−71.19\% blended buy-and-hold — and failed only against the COVID flash-crash, where a 252-day
trend signal was structurally too slow to flip risk-off before the gap-down. This in-sample
sub-period evidence, not the bull-market hold-out, is the best in-sample (ex-post-selected, not out-of-sample) demonstration of the
signals' core value proposition.

---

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

## Section 11. Robustness Analyses and Threats to Validity

An independent skeptical review (a `claude-sonnet-4-6` "quantitative-analyst reviewer," run over this manuscript and the underlying `results/*.json`; full list in `paper/review_accounting.md`) raised 41 issues. We summarise the substantive ones here rather than silently revise them, because most are inherent to a completed, single-analyst, three-ticker study and bound the strength of our claims.

**Selection and data-snooping — now tested (Findings 23, 23b, 24).** GE was originally selected on the dependent variable; a pre-registered, outcome-blind credit-event universe (Finding 24) addresses this directly — 01a's drawdown reduction generalizes to 7 of 8 sector-selected names (mean +14.4 pp), with GE matched by Citigroup, so the mechanism is repeatable, not a GE artifact (coverage caveat: 8 of 22 names ran; energy/retail unsampled). On multiple comparisons, White's Reality Check over the 24 configurations searched (Findings 23, 23b) finds that after correction no configuration beats buy-and-hold on mean return (RC p = 1.0), and Combo 1's Calmar advantage — the single best and internally-correct selection — is significant nominally (p = 0.011) but not after the data-snooping correction (p ≈ 0.32). Combo 1 is therefore reported as the best configuration found with a suggestive-not-established drawdown advantage. Hyperparameters were still set on the full in-sample period, so implicit tuning remains a caveat.

**Out-of-sample and bear-window caveats.** The 2024–2026 hold-out is a *single bull regime* (~594 days); all OOS metrics are regime-conditional. OOS Calmar 1.33 is not a robustness proof — passive buy-and-hold GE achieved a higher OOS Calmar (2.56), so Combo 1 did not beat passive in the hold-out. The bear-window sub-periods (Finding 19b) are *in-sample and ex-post selected* (now labelled as such above): they illustrate the mechanism but are not out-of-sample evidence.

**Label/backtest overlap.** The 30-trading-day forward-return labels training 01c-i/ii/04 overlap the same in-sample period later backtested, so the AAPL backtest is partly in-sample for those models (noted in F09); GE is out-of-company, mitigating but not eliminating this for the headline GE results.

**Agent-layer claims are weak-sample.** Each agent made only 5–13 trades; the Sharpe differences (including agent_momentum's −0.04 vs 02a's −0.23) are not statistically distinguishable from zero, and no random-signal Monte-Carlo control was run. Two of six agents ran on degraded data (press→price fallback; intraday→daily proxy), and agents decided monthly (every 21 bars) versus the algorithms' daily cadence — so "the agent layer adds no alpha" is confounded with "monthly decisions lose to daily rules" and effectively rests on ~3 valid agents. agent_edgar's all-cash, zero-trade outcome is degenerate and is treated as inconclusive, not as evidence.

**Metric and cost robustness (Findings 22, 25).** Negative Sharpe alongside positive total return is an artifact of subtracting a 4% annual risk-free rate (underperformance versus cash, not a loss). A cost-sensitivity sweep (Finding 22) shows the daily rankings are stable across 0–20 bps, and that the intraday strategy is already a net loser at zero cost (−7.0%) — so the transaction-cost frequency wall amplifies an already-weak signal rather than killing a good one. A frequency-matched random-signal control (Finding 25) confirms 01a's drawdown reduction is non-random (0 of 1000 random signals reached −57.1%, because its exits are event-clustered against real crashes). The TF-IDF model's macro-F1 (0.351) remains only marginally above a majority-class baseline and rests on leaked identity tokens (dates, CEO names, SEC CIKs; F12/F12b).

**Net effect on the conclusions (post-rigor).** After the Session-11 robustness work the picture is sharper. The *mechanism-level* claims are supported: the EDGAR drawdown reduction generalizes across credit names (F24), is non-random in its timing (F25), survives 0–20 bps costs (F22), and is carried by the frequency detector (F21); and on EDGAR no text/ML/LLM method beats keywords. The *superlatives* are qualified: no configuration beats buy-and-hold on mean return after correction (F23), and Combo 1's risk-adjusted advantage is the best found but not data-snooping-robust (F23b, adjusted p ≈ 0.32). The honest summary: the marketed edges did not beat simple baselines; the simple baselines are *drawdown reducers* whose in-sample drawdown-control mechanism is now well-supported, but whose out-of-sample, selection-corrected superiority over passive buy-and-hold remains unproven.

**Erratum and addendum (September 2026; Findings 81–83) — the EDGAR text-model comparison.** A post-publication code audit found that module 01b's cached FinBERT scores were all exactly zero: the scorer read only the first 2,048 characters of each 8-K, which is always the SEC cover page, and mapped its "neutral" label to 0. The "01b — FinBERT zero-shot" row in Section 3 and its −57.1% GE drawdown therefore measured the filing-frequency detector alone, not FinBERT; the same 512-token window trained 01c-i/ii on cover pages. The corrected comparison strengthens rather than changes the conclusion. Three follow-ups, all in-sample and (where new data was fetched) pre-registered: (i) an event-driven replay giving FinBERT the whole primary document (20× more compute) leaves the GE drawdown at −57.1% and produces no positive correlation with forward 30-bar returns (Finding 81); (ii) fetching the EX-99 exhibits — the actual press releases, 54–57% of filings — and scoring those leaves the drawdown identical and ρ ≈ 0 (Finding 82, pre-registered decision rule failed on both criteria); (iii) retraining 01c-i/ii on the filing body with the classifier head correctly aligned raises eval macro-F1 from 0.22 to 0.30–0.34 but the models still predict zero bearish filings, so the backtests equal the frequency-only run (Finding 83). The Claude variant (01c-iii) already received an 8,000-character window that covered the full primary document for 77% (GE) / 91% (AAPL) of filings, so its Finding 09 result stands as is. The finding count is therefore "keyword ≥ Claude ≈ frequency-only = FinBERT (any text, any compute) = fine-tuned FinBERT/DistilBERT", and the sentence in Section 8.1 that the five text methods "converge" should be read as: four of them add nothing to the frequency detector and one of them (01b) never contributed a score. Two engine corrections from the same audit do not touch any headline metric: the win-rate statistic in `results/*.json` was computed by pairing consecutive fills rather than round trips (the definition in Section 2 is the corrected one; the two cited win rates of 0.42 in Section 3 were produced by the old formula), and the 01a/01b share count is fixed at the first bar's price for the whole history (buy-and-hold uses the identical sizing, so relative comparisons and all drawdown figures hold). Full detail: `AUDIT_2026-09-16.md`, `experiments/ml_replay/REPORT.md`, RESEARCH_NOTES F81–F83.

---

---

*References to internal findings (F01–F19b) map to RESEARCH_NOTES.md.*
