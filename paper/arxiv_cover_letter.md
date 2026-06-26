# Cover Letter

**Title:** Marketed Sources of Edge Do Not Beat Simple Baselines: A Single-Engine, No-Look-Ahead Comparison of EDGAR Sentiment, Multi-Source News, Intraday Signals, LLM Agents, and Capital Allocation

**Author:** Neil Gupta (independent research)

To the editors / moderators,

I am submitting this manuscript as an independent researcher. The work is a methodological, mostly **negative-results** study in empirical trading-strategy evaluation: it runs 14 single-strategy modules, a six-agent LLM decision layer, and a portfolio-allocation layer through one identical backtesting engine, under strict no-look-ahead constraints and a held-out 2024-onward period, to ask which widely-marketed sources of trading edge actually beat simple baselines when tested fairly.

The contributions are: (1) a single-engine, like-for-like comparison framework; (2) the finding that across six EDGAR text methods — keywords, two FinBERT variants, DistilBERT, TF-IDF, and an LLM (claude-sonnet-4-6) — none beats the keyword baseline, because the edge lies in a filing-frequency detector, not sentiment (demonstrated by ablation and a random-signal control); (3) a transaction-cost "frequency wall" for intraday strategies; and (4) evidence that naive equal-weight diversification is the best in-sample configuration, though not robust to multiple-comparison correction. I have deliberately foregrounded the limitations: an independent adversarial review and a dedicated robustness section (cost-sensitivity, White's Reality Check, a pre-registered credit-event universe, and Monte-Carlo controls) qualify the claims rather than overstate them.

All results are reproducible from the accompanying code and data (`results/*.json`, `run_*.py`). I confirm the work is original, not under review elsewhere, and contains no real-money trading (paper/simulation only).

Thank you for your consideration.

Neil Gupta
