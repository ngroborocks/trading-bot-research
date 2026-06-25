# Research Paper Outline
### Modular Backtesting of News, Filing, Technical, and LLM Trading Signals: Drawdown Reduction, Transaction-Cost Frequency Walls, and the Robustness of Naive Diversification

*Generated Session 8. In-sample 1962/1980/1993–2023; out-of-sample 2024-01 to 2026-05. One `BacktestEngine` for every result (capital $100k, commission 0.1%, slippage 0.05%, signals `.shift(1)`, no look-ahead).*

---

## 1. Abstract
We build a modular backtesting framework that runs 14 single-strategy modules, an LLM-agent layer, and a portfolio-allocation layer through one identical execution engine, enabling apples-to-apples comparison. Across SEC EDGAR filings, multi-source news sentiment (FinBERT over EDGAR/GDELT/NYT/Benzinga), price technicals, and intraday data, we find: (1) text-based EDGAR signals are **drawdown reducers, not alpha generators**, and four different NLP methods (keywords, zero-shot/fine-tuned FinBERT, DistilBERT, TF-IDF+LogReg) converge to the *same* result because the edge lives in a filing-frequency detector, not sentiment; (2) **transaction costs impose a frequency wall** that makes any high-turnover intraday strategy structurally unprofitable at retail costs, so that *better-timestamped news data makes intraday performance worse*; (3) **naive equal-weight diversification** of instrument-routed signals produces the best risk-adjusted result in the study and **generalizes out-of-sample**, beating risk-parity and Kelly. We further specify (but, lacking API access, do not evaluate) an LLM-agent layer.

## 2. Methodology
- **Fair-backtest principle:** one `BacktestEngine` instance, identical params, for every strategy; metrics = total return, Sharpe, max drawdown, Calmar, win rate, trade count.
- **No look-ahead:** strategies receive only `data[:i+1]`; signals pre-computed with `.shift(1)`; news/filing signals use only items strictly before the decision date.
- **Hold-out discipline:** data ≥ 2024-01-01 untouched until Phase E (engine raises on accidental use).
- **Data:** OHLCV (yfinance, split-adjusted) for AAPL/GE/SPY; EDGAR 8-Ks (AAPL 232, GE 361); GDELT (3.2k) + NYT (2.6k) AAPL news; Benzinga news (AAPL 14k, GE 1.4k, SPY 39k, second-level timestamps); 1-minute bars (AAPL/GE/SPY, 2020-2023, split-adjusted, ~390k RTH bars each).
- **Compute:** transformer training/inference on a single GPU (4070 Ti, cuda:1; 5090 masked).

## 3. Long-Term Signal Modules (daily)
- **3.1 EDGAR filings (01a keyword / 01b FinBERT zero-shot / 01c-i FinBERT fine-tuned / 01c-ii DistilBERT / 04 TF-IDF+LogReg).** *Findings 03, 08, 09, 12.* All converge to GE max-DD −57.1% (from −85.5% buy & hold); keyword baseline is best on return; ML adds nothing because the **filing-frequency-spike detector** (not sentiment) drives the exits. Best classifier (TF-IDF, macro-F1 0.35) ≠ best trader. Data scarcity (208 labels, 40 bearish) caps ML.
- **3.2 Price technicals (02a 12-1 momentum / 02b z-score mean-reversion / 02c ADX).** *Finding 10.* 02a momentum is the only signal to beat buy & hold risk-adjusted on its natural instrument (SPY: Calmar 0.26 vs 0.18, DD −33.7% vs −54.7%). Mean-reversion and ADX disappoint on trending equities.
- **3.3 Multi-source news sentiment (03 EDGAR+GDELT+NYT / 09 +Benzinga).** *Findings 11, 15.* FinBERT on news ≈ buy & hold on AAPL; **adding sources monotonically failed to help** (3→4 sources lowered return). News risk-off extracts no value on a persistently-positive-news stock.
- **3.4 Press releases (08).** *Finding 14.* No free separable historical PR archive (IR pages recent-only; wires paid; Benzinga untagged); content already captured via EDGAR EX-99.1. Scaffold built; **blocked**.
- **Central long-term result:** signals are **instrument-specific** — EDGAR → single names with credit risk; momentum → indices; nothing beats buy & hold on a relentless compounder (AAPL).

## 4. Intraday Modules (1-minute)
- **05 technicals (VWAP/RSI/MACD/EMA), 06 daily-news overlay, 07 combined, 10 timestamped-news.** *Findings 13b, 16.*
- **The transaction-cost frequency wall:** at 0.15%/fill, `(0.9985)^N` dominates. 05/07 (~4,900 trades) and 10 (2,098 trades) lose ~99%; 06 (46 trades) is the only viable intraday strategy (+106%, Sharpe 0.60). **Upgrading to second-level Benzinga timestamps (10) made performance worse** by inviting 45× more trades. Frequency, not signal or data quality, decides intraday viability.

## 5. LLM Agent Layer (Phase C) — *specified, blocked*
- *Finding 17.* `base_agent` (claude-sonnet-4-6, chain-of-thought, prompt caching, decision logging, cost-bounded ~monthly decisions) + six specialists (edgar/momentum/news/press/intraday/meta) with look-ahead-free state functions. Backtest harness compares each agent to its algorithmic equivalent. **Blocked** on API key; plumbing validated in mock mode. The open question: does LLM reasoning beat the rule-based signal?

## 6. Capital Allocation (Phase D)
- *Finding 18.* Portfolio-of-strategies: combine standalone return streams under equal / risk-parity / Kelly allocators (trailing 60-day, look-ahead-free).
- **Combo 1 (momentum SPY + EDGAR GE), equal-weight: Calmar 0.29, max DD −28.5% — the best risk-adjusted result in the study, beating both standalones.** **1/N beat risk-parity (0.17) and Kelly (0.21)** (DeMiguel-Garlappi-Uppal 2009). Combo 4 (cross-frequency LT+DT) diversifies but doesn't beat its best sleeve.

## 7. Out-of-Sample Results (Phase E)
- *Finding 19.* OOS 2024-01..2026-05 was a **strong bull market** (buy & hold Sharpe 1.1-1.4). No active strategy beat buy & hold; all generalized without catastrophic overfit; **Combo 1 equal-weight was the most robust** (Calmar 0.29→1.33, lowest OOS drawdown). 02a-AAPL momentum degraded most.

## 8. Discussion
- Why sentiment loses to frequency on filings; why classification accuracy ≠ trading P&L.
- The structural inevitability of the intraday cost wall and its implication for retail day-trading.
- Why naive diversification wins: estimation error in risk-parity/Kelly vs the robustness of 1/N.
- Regime dependence: drawdown-reduction signals are un-testable for *edge* in a bull hold-out; only robustness is shown.
- Threats to validity: tiny EDGAR label set; AAPL-only news; no OOS crisis; survivorship (3 hand-picked tickers); single-GPU compute limits.

## 9. Conclusion
A disciplined, single-engine comparison shows the marketed sources of edge (ML sentiment, multi-source news, high-frequency intraday signals, richer data) **do not** beat simple baselines, while the unglamorous wins are **a filing-frequency detector, time-series momentum on indices, and equal-weight diversification**. The LLM-agent question remains open and is the natural next study.

## 10. Future Work
Unblock the Anthropic key (agent layer, Claude EDGAR reasoning); fetch GE/multi-ticker news to test multi-source on credit-event stocks; expand the EDGAR label set across many tickers; obtain an OOS bear market; institutional-cost intraday re-test; broaden the universe beyond 3 tickers.

---
*All numbers reproducible from `results/*.json` and the `run_*.py` scripts; full per-finding detail in `RESEARCH_NOTES.md` (Findings 01–19).*
