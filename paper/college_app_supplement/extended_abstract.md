# Marketed Sources of Trading Edge Do Not Beat Simple Baselines: An Extended Abstract

**Neil Gupta — independent quantitative-finance research (high-school junior)**

## 1. Motivation

Retail trading platforms, educators, and data resellers market several distinct sources of "edge" to individual investors. Four are especially prominent: (1) machine-learning and large-language-model (LLM) sentiment analysis of SEC filings, with pre-trained financial transformers such as FinBERT sold as turnkey alpha; (2) multi-source news aggregation, on the premise that stacking more feeds yields a more robust signal; (3) autonomous LLM "agents" that reason over market state and act with judgment a fixed rule supposedly cannot encode; and (4) high-frequency intraday signals from minute-level prices and timestamped news.

Each claim is plausible in isolation. What is largely missing — from popular material and much of the academic literature alike — is a disciplined, head-to-head comparison. These methods are typically evaluated on different instruments, over different windows, with different cost assumptions and different (often unstated) defenses against look-ahead bias. Under those conditions almost any signal can be made to look attractive, and a reader cannot tell whether an apparent edge reflects the signal, the backtest setup, or the absence of realistic frictions. I set out to hold the measurement apparatus fixed and ask a single question: *of the things people say give a trading edge, which actually beat simple baselines when tested fairly?*

## 2. Methodology

**One engine, identical parameters.** Every result — each strategy module, the agent layer, and the portfolio layer — runs through one `BacktestEngine` instance with fixed parameters: initial capital $100,000, commission 0.1% per fill, slippage 0.05% per fill (0.15% combined per fill). These are never changed between runs, so all comparisons are apples-to-apples.

**No look-ahead.** At bar *i* a strategy receives only the slice `data[:i+1]`; every signal is `.shift(1)`'d so a signal computed from bar *i* can only act on bar *i+1*. News and filing signals use only items time-stamped strictly before the decision. The portfolio allocators compute weights from trailing 60-day statistics, also shifted.

**Hold-out discipline.** All data dated 2024-01-01 or later was sealed as an out-of-sample test set and untouched during development; the engine raised an error on accidental use. The hold-out (2024-01-02 to 2026-05-15, ~594 trading days) was opened only once, for the final out-of-sample evaluation.

**Metrics.** Total return, annualized Sharpe (risk-free 4%), maximum drawdown, Calmar (annualized return / |max drawdown|), and win rate. For one-minute modules, Sharpe and Calmar were recomputed with the correct intraday annualization (252 × 390 ≈ 98,280 bars/year), since the engine hard-codes 252.

**Data.** AAPL / GE / SPY daily OHLCV (split-adjusted; histories from 1962/1980/1993); 593 EDGAR 8-K filings (AAPL 232, GE 361); GDELT (3.2k, AAPL), NYT (2.6k, AAPL), and Benzinga (AAPL 14,197 / GE 1,416 / SPY 39,067) news; and ~390k regular-trading-hours one-minute bars per ticker (2020–2023).

## 3. What was built (high level)

The system has three layers, all routed through the single engine.

**14 single-strategy modules.**
- *EDGAR filing signals (5):* keyword baseline (01a); FinBERT zero-shot (01b); fine-tuned FinBERT and from-base DistilBERT (01c-i/ii); TF-IDF + logistic regression (04); plus a sixth variant, Claude per-filing reasoning (01c-iii). All share one composite: a trailing-30-day sentiment term plus a filing-*frequency*-spike term (a z-score > 1.5 on the trailing 8-K count forces an exit to cash).
- *Price technicals (3):* 12-1 time-series momentum (02a), z-score mean-reversion (02b), ADX trend filter (02c).
- *Multi-source news (2):* EDGAR + GDELT + NYT (03), then + Benzinga (09), each scored with FinBERT.
- *Intraday, one-minute bars (4):* technicals (05), a daily-news overlay (06), the two AND-ed (07), and second-level Benzinga news (10).
- *Press releases (08):* blocked — no free, separable historical PR archive exists; a scaffold is in place.

**A 6-agent LLM layer.** Each rule-based signal is replaced by a Claude agent (`agent_edgar`, `agent_momentum`, `agent_news`, `agent_press`, `agent_intraday`, plus a portfolio-chief `agent_meta`) that reads the same look-ahead-free state and decides via chain-of-thought, returning a JSON action. To bound cost, each agent decides every 21 bars (~monthly) and holds between decisions. Evaluated on GE 2015–2023, a deliberately hard credit-event window.

**A portfolio-allocation layer.** Three allocators — equal-weight (1/N), risk-parity, and Kelly — combine standalone strategies as weighted sums of their daily return streams, with weights from trailing 60-day statistics.

## 4. Key results

**Table 1. Best risk-adjusted result per category (in-sample), and the central convergence.**

| Category | Instrument | Strategy | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| EDGAR risk-off | GE | 01a keyword | 0.33 | −57.1% | 0.16 |
| Technical | SPY | 02a 12-1 momentum | 0.38 | −33.7% | 0.26 |
| Multi-source news | AAPL | *(none beat buy & hold)* | 0.52 | −82.0% | 0.23 |
| Intraday | AAPL | 06 news overlay (46 trades) | 0.60 | −36.4% | 0.55 |
| **Portfolio** | SPY+GE | **Combo 1 equal-weight** | **0.36** | **−28.5%** | **0.29** |
| LLM agents | GE | *(none beat algo; all Sharpe ≤ 0)* | — | — | — |

**EDGAR convergence (GE, in-sample).** Six text methods land at the *identical* maximum drawdown:

| Method | Total return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| 01a keyword | 21,541% | 0.33 | −57.1% | 0.16 |
| 01c-i FinBERT (fine-tuned) | 20,886% | 0.33 | −57.1% | 0.16 |
| 01c-ii DistilBERT | 20,970% | 0.33 | −57.1% | 0.16 |
| 01c-iii Claude (reasoning) | 19,057% | 0.32 | −57.1% | 0.15 |
| 04 TF-IDF + LogReg | 20,886% | 0.33 | −57.1% | 0.16 |
| buy & hold | 15,367% | 0.29 | −85.5% | 0.10 |

The convergence is the result: the edge lives in the shared filing-frequency detector, not in any sentiment model. The fine-tuned transformers collapse to the majority class (DistilBERT predicts 100% bullish), so their composite only crosses the exit threshold when the frequency term fires. An ablation confirms this — frequency-only reproduces the full −57.1% drawdown; sentiment-only reaches only −63.0%.

**Intraday cost wall (AAPL, one-minute, 2020–2023).** Module 05 (4,914 trades) returns −99.9%; module 07 (4,933 trades) −99.9%; module 10 second-level news (2,098 trades) −92.2%; only module 06 (46 trades) survives at +106.6% (Sharpe 0.60). At 0.15% per fill the factor $(0.9985)^N$ dominates: $(0.9985)^{4900} \approx e^{-7.4} \approx 0.0006$. Better-timestamped data made it worse by inviting more trades.

**Diversification (Combo 1, SPY momentum + GE EDGAR, 1993–2023).** Equal-weight reached Calmar 0.29 and drawdown −28.5%, beating both standalone sleeves and beating risk-parity (0.17) and Kelly (0.21). This reproduces DeMiguel, Garlappi, and Uppal (2009): with noisy trailing estimates, naive 1/N is hard to beat. The same allocator applied to the five edge-less agents produced a negative-Sharpe portfolio — diversification amplifies edge but cannot create it.

**Agents (GE 2015–2023).** Every agent and both runnable algorithmic baselines posted Sharpe ≤ 0. The only relative bright spot, `agent_momentum` (−0.04 vs the rigid 02a's −0.23), rests on 13 trades and is not statistically distinguishable from zero. `agent_edgar` never invested (a degenerate, inconclusive outcome under the flat-start convention).

**Out-of-sample (2024–2026).** Every in-sample-sound strategy generalized without catastrophic overfit, and Combo 1 had the lowest out-of-sample drawdown (−19.0%). But the hold-out was a bull market — buy-and-hold Sharpe rose to 1.1–1.4 — so no active strategy beat buy-and-hold, and passive GE buy-and-hold (OOS Calmar 2.56) beat Combo 1 (1.33). The hold-out confirms robustness, not edge.

## 5. What I learned, and how I would improve it

The clearest lesson is that the unglamorous structural factor usually dominates the sophisticated one: a document *counter* beats six sentiment models, trade *frequency* beats signal quality intraday, and a parameter-free *1/N* rule beats two "optimized" allocators. A second lesson is methodological — **the best classifier is not the best trader.** TF-IDF won on macro-F1 (0.351) yet traded no better than keywords, because its accuracy came from leaked date and boilerplate tokens, not financial meaning; classification accuracy and trading P&L are different objectives.

The most valuable thing I did was invite an adversarial review: I ran an LLM "quantitative-analyst reviewer" against my own manuscript and the underlying `results/*.json`, and it raised 41 issues. The substantive threats it surfaced, and how I responded:

- **Selection bias.** GE was chosen *because* it had a known 2015–2019 distress episode, so its drawdown reduction is an in-sample fit on a hand-picked stock, not generalizable alpha. I now hedge every GE-specific claim as in-sample and list a survivorship-bias-free credit-event universe as the key missing test.
- **Multiple comparisons.** Roughly 100 strategy/instrument/allocator configurations were examined and the winner selected ex-post, with no White's Reality Check or Bonferroni correction. I now present the headline findings as *directional, mechanism-level* results whose magnitudes carry a data-snooping discount, not as confirmed superlatives.
- **No out-of-sample crisis.** The bull hold-out cannot test a drawdown reducer. The bear-market evidence I rely on (EDGAR cutting GE's 2008 drawdown from −82.7% to −27.4%) is in-sample and ex-post-selected — I label it as such rather than as out-of-sample proof.
- **Weak agent samples.** With 5–13 trades per agent, the agent Sharpe differences are not estimable; I reframed the agent comparison as qualitative.
- **Cost and metric caveats.** The 0.15% cost is not stress-tested (a sensitivity sweep at 0/5/10/20 bps is the top open item), and a negative Sharpe with positive return is an artifact of the 4% risk-free benchmark, not a loss.

If I extended the project, my priorities follow directly from those threats: (i) re-run the headline results across a transaction-cost sweep; (ii) apply a multiple-comparison-aware test before headlining any winner; (iii) validate the EDGAR signal on a pre-registered, survivorship-bias-free universe of distressed names; and (iv) add a random-signal Monte-Carlo control and a daily-cadence agent run to de-confound "monthly decisions" from "LLM reasoning."

**The honest summary.** The marketed edges did not beat simple baselines in this study. The quiet winners — a filing-frequency counter, index momentum, and equal-weight diversification — are drawdown reducers, not money-printers, and I have demonstrated their *robustness* out-of-sample but their *edge* only in-sample. Showing both together on the same unseen data remains the decisive missing test, and saying so plainly is part of the result.

## 6. Follow-up: I ran the tests I had flagged as missing (later sessions)

After this abstract I stopped hedging and actually ran the four tests listed in §5 — pre-registering each design in git *before* touching the out-of-sample data:

- **Transaction-cost sweep (F22):** daily rankings are stable from 0–20 bps; the intraday collapse is a genuine cost wall, not a single-cost-assumption artifact.
- **Multiple-comparison correction (F23, F70):** White's Reality Check across the config family — **no strategy beats buy-and-hold on mean return after correction**, and Combo 1's Calmar advantage is not snooping-robust (nominal *p* 0.011 → adjusted ~0.32). Across **7 pre-registered capital-manager variants**, **none beats naive 1/N out-of-sample** (RC *p* ≈ 0.92).
- **Pre-registered distressed universe (F24):** the EDGAR drawdown reduction generalizes to **7 of 8** names — GE is not unique — the one effect that survives scrutiny (energy/retail remain unsampled).
- **Random-signal control (F25):** the EDGAR signal's timing beats 1,000 frequency-matched random signals — it is event-clustered, not luck.
- **Every sentiment method scores at chance (F80):** a later benchmark found keywords, FinBERT, DistilBERT, TF-IDF, Claude, and four local open-weight models all at **0.46–0.51 directional accuracy** on the forward-return label — the "counting, not reading" result confirmed from a new angle. (A free local model does the bulk scoring at ~$0 vs ~$44/10k docs on Claude — a cost result, not an accuracy one.)
- **Live forward test:** I deployed the lowest-drawdown book (a "champion stack," OOS max drawdown **−18.3%**) on a live Alpaca **paper** account as a genuinely fresh out-of-sample test, with a pre-registered first-evaluation date and a no-early-peeking rule.

Doing the work I had flagged as missing did not rescue the strategies — it **confirmed the null under correction**, alongside one honestly-robust risk-reduction effect. Reaching that outcome by running the tests that could have overturned it is the contribution.

*Full paper: `paper/full_paper.md` (~14,000 words); threats-to-validity addendum and full reviewer accounting in `paper/review_accounting.md`; later work in `paper/supplements/` (Sessions 12–16). All numbers reproducible from `results/*.json` (`python scripts/smoke_test.py`).*
