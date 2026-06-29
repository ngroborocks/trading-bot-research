# Modular Backtesting of Trading Signals — One-Page Summary

**Question:** Of the things claimed to give a stock-trading edge — ML/LLM sentiment, multi-source news, high-frequency intraday signals, autonomous LLM agents, "optimized" allocation — which actually beat simple baselines when tested fairly?

**Method:** 14 strategy modules + a 6-agent LLM layer + a portfolio layer, all run through **one identical engine** — $100,000 capital, 0.1% commission, 0.05% slippage, every signal lagged one bar (no look-ahead), and a strict 2024+ hold-out untouched during development. Data: AAPL/GE/SPY price (1962–2026), 593 EDGAR 8-Ks, GDELT/NYT/Benzinga news, and ~390k 1-minute bars per ticker.

---

## Three Key Findings

**1. On SEC filings, the edge is *counting*, not *reading*.**
Six text methods — keywords, FinBERT (×2), DistilBERT, TF-IDF, and Claude reasoning — **all converge to the identical GE drawdown of −57.1%** (from −85.5% buy-and-hold). The protection comes from a filing-*frequency*-spike detector, not sentiment. The best classifier (TF-IDF, macro-F1 0.351) traded no better; even Claude and a full LLM-agent layer failed to beat the keyword baseline.

**2. A transaction-cost frequency wall kills intraday trading.**
A 1-minute technical strategy returns **−99.9% over 4,914 trades** — pure cost decay. Upgrading to second-level news timestamps made it *worse* (−92.2%) by inviting more trades. Only the 46-trade overlay survived (+106.6%).

**3. Naive equal-weight diversification is the best — and most robust — result.**
Equal-weighting momentum (SPY) + EDGAR (GE) gave **Calmar 0.29 in-sample → 1.33 out-of-sample**, beating risk-parity (0.17) and Kelly (0.21). Diversification amplifies edge but can't create it: the same method on the (edge-less) agents lost money.

**4. More rigor + breadth (Sessions 11–16) sharpened the same answer — and it's live.**
Added ~25 more strategy families, 7 *pre-registered* capital-manager variants, and a best-of-category "champion stack," under White's Reality Check + pre-registration. **None beats naive 1/N out-of-sample** (RC p ≈ 0.92–0.97); pre-registration dissolved a tempting in-sample winner. The champion stack now runs on a live Alpaca **paper** account (lowest OOS drawdown −18.3%, but lowest return too). A free local LLM scores bulk sentiment at $0 (vs ~$44/10k docs on Claude) — cost win, no edge change.

---

## Master Scoreboard (best risk-adjusted per category)

| Category | Winner | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| EDGAR (single name, GE) | 01a keyword | 0.33 | −57.1% | 0.16 |
| Technical (index, SPY) | 02a 12-1 momentum | 0.38 | −33.7% | 0.26 |
| Multi-source news (AAPL) | *(none beat buy & hold)* | 0.52 | −82.0% | 0.23 |
| Intraday (AAPL) | 06 news overlay (46 trades) | 0.60 | −36.4% | 0.55 |
| **Portfolio** | **Combo 1 equal-weight** | **0.36** | **−28.5%** | **0.29** |
| LLM agents (GE) | *(none beat algo; all Sharpe ≤ 0)* | — | — | — |

## The Crisis Test (the bull hold-out couldn't show the edge)

The 2024–2026 hold-out was a bull market. Replaying historical crashes isolates the real value:

> **2008 GFC: the EDGAR signal cut GE's drawdown from −82.7% to −27.4%** (a 55-point reduction); momentum cut SPY's from −55.2% to −15.5%; the equal-weight combo landed at −19.8% vs −71.2% buy-and-hold.

**Bottom line:** the marketed edges didn't beat simple baselines. The quiet winners were a document-frequency counter, index momentum, and equal-weight diversification — drawdown reducers, not money-printers.

*Full detail: `paper/full_paper.md` (~13,000 words); 80 findings (F01–F80) in `RESEARCH_NOTES.md` + `RESEARCH_NOTES_INDEX.md`; Sessions 12–16 in `paper/supplements/`; all numbers reproducible from `results/*.json`.*
