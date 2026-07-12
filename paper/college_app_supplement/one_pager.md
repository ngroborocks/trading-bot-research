# Do the Marketed Sources of Trading "Edge" Beat Simple Baselines? A One-Engine, Fair Comparison

**Neil Gupta — independent quantitative-finance research (high-school junior)**

## The question

A large industry markets four sources of stock-trading "edge" to individual investors: machine-learning and large-language-model (LLM) sentiment on SEC filings, multi-source news aggregation, high-frequency intraday signals, and autonomous LLM "agents." These are almost never compared apples-to-apples — they get tested on different stocks, different windows, and different cost assumptions, so any of them can be made to look good. I wanted to know what happens when every method is forced through the *same* test. So I built one.

## The method

I built a modular backtesting framework and ran **14 strategy modules, a 6-agent LLM layer, and a portfolio layer through one identical engine**: $100,000 starting capital, 0.1% commission, 0.05% slippage, every signal lagged one bar so no decision can use future data, and a strict 2024-onward hold-out I never looked at during development. Same engine, same costs, every time — that is what makes the comparison fair. Data: AAPL / GE / SPY prices, 593 EDGAR 8-K filings, GDELT / NYT / Benzinga news, and roughly 390,000 one-minute bars per ticker.

## Three findings (one headline number each)

1. **On SEC filings, the edge is *counting*, not *reading*.** Six text methods — hand-coded keywords, FinBERT (zero-shot and fine-tuned), DistilBERT, TF-IDF, and Claude reasoning over each filing — all converge to the **identical GE maximum drawdown of −57.1%** (versus −85.5% for buy-and-hold). The protection comes from a filing-*frequency*-spike detector, not from any sentiment model. The best classifier (TF-IDF, macro-F1 0.351) traded no better than keywords, and its accuracy turned out to rest on leaked date and boilerplate tokens.

2. **A transaction-cost frequency wall kills high-frequency trading.** A one-minute technical strategy returns **−99.9% over 4,914 trades** — not because the signal was wrong, but because 0.15% per fill compounds as $(0.9985)^N$. Upgrading to second-by-second news timestamps made it *worse* (−92.2% over 2,098 trades) by inviting more trading. The only intraday strategy that survived traded just 46 times (+106.6%).

3. **Naive equal-weight diversification is the best result in the study.** Equal-weighting two simple, uncorrelated sleeves — momentum on SPY and the EDGAR detector on GE — gave **Calmar 0.29 in-sample**, beating "risk-parity" (0.17) and "Kelly" (0.21) allocation, and the smallest out-of-sample drawdown of any active strategy (−19.0%). Diversification amplifies a real edge but cannot create one: the same method applied to the edge-less LLM agents produced a losing portfolio.

## The honest caveats

I take these seriously, and an LLM "adversarial reviewer" I ran against my own paper flagged most of them. **GE was chosen because it had a known 2015–2019 distress episode**, so its drawdown result is an in-sample fit on a hand-picked stock, not proven generalizable edge. **Around 100 strategy/instrument/allocator configurations were examined** and the winner was selected after the fact, with no multiple-comparison correction — so the headline Calmar should carry a data-snooping discount. **The 2024–2026 hold-out was a bull market**, which by construction cannot test a signal whose whole job is loss-protection; the bear-market evidence (e.g., the EDGAR signal cutting GE's 2008 drawdown from −82.7% to −27.4%) is in-sample, not out-of-sample. And the agents traded only 5–13 times each, too few for their Sharpe differences to be statistically meaningful.

## What I did about them (later sessions)

I then ran exactly the tests those caveats called for, pre-registering each design in git before looking at the out-of-sample data: a **cost-sensitivity sweep** (rankings stable 0–20 bps), a **multiple-comparison correction** (White's Reality Check — nothing beats buy-and-hold after correction; across 7 pre-registered allocator variants, none beats naive 1/N out-of-sample, RC *p* ≈ 0.92), a **pre-registered distressed universe** (the EDGAR drawdown reduction generalizes to 7 of 8 names — GE is not unique), and a **random-signal control** (the EDGAR timing beats 1,000 random signals). A later benchmark also found **every sentiment method — keywords, FinBERT, DistilBERT, TF-IDF, Claude, and four local models — scores at chance (0.46–0.51)**, confirming "counting, not reading" from a new angle. I deployed the lowest-drawdown book (OOS max drawdown −18.3%) on a live Alpaca **paper** account as a fresh forward test. The follow-up **confirmed the null under correction** rather than rescuing any strategy.

**Bottom line:** the marketed edges — ML/LLM sentiment, multi-source news, high-frequency data, autonomous agents — did not beat simple baselines in this study, and did not survive correction when I later tested them properly. The quiet winners were a document-frequency counter, index momentum, and equal-weight diversification. They are drawdown reducers, not money-printers — which is the most honest thing the project can say.

*Full paper: `paper/full_paper.md` (~14,000 words); later work in `paper/supplements/`. All numbers reproducible from `results/*.json` (`python scripts/smoke_test.py`).*
