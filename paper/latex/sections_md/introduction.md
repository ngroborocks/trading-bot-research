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

