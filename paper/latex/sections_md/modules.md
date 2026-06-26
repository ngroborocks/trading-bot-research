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

