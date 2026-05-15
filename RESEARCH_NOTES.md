# Research Notes

Running log of findings, surprises, and decisions that should inform the paper.

---

## Finding 01 — EDGAR keyword signal is nearly dead on AAPL (Session 3)

**What happened:** Module 01a showed near-zero alpha vs AAPL buy-and-hold even after fixing position sizing.

**Root cause — two separate issues:**

1. **Wrong vocabulary.** Original bullish keywords ("record revenue", "beat estimates") are press-release language, not SEC filing language. 8-K filings announce *events* (buybacks, acquisitions, dividends), not results. Fixed: replaced with 8-K-appropriate terms ("share repurchase program", "cash dividend", "definitive agreement", etc.).

2. **AAPL is the wrong test stock.** AAPL almost never files a bearish 8-K. It has no material weaknesses, no going-concern warnings, no restructurings. The signal correctly identifies this as "nothing bad happening" — but on a 26,000% compounder, any time you're not fully invested you lose.

**Design fix:** Changed default position from *half* to *full*. The signal is now purely a risk-off trigger: fully invested by default, exits to cash on a bearish composite. Rationale: EDGAR frequency spikes and bearish keywords indicate downside risk, not upside opportunity — the strategy should protect against losses, not time entries.

**Better test stock:** GE (General Electric). Had massive restructuring 2015–2019: goodwill impairments ($22B write-down in 2018), going concern warnings from auditors, regulatory actions, SEC investigation into accounting. These events appear verbatim in 8-K filings. Expectation: EDGAR signal exits GE before the worst of the 2018–2019 collapse, significantly reducing drawdown vs buy-and-hold.

**Paper implication:** Module 01a will be presented as a *drawdown-reduction* signal, not an alpha signal. The comparison metric for module 01a is max drawdown and Calmar ratio, not total return. Total return comparison belongs to modules 01b/01c where ML/LLM can generate genuine bullish signals.

---

## Finding 02 — FinBERT + custom ML train/test split idea (Session 3)

**User suggestion:** Train a custom model on 8-K filings labeled with forward returns (up/down), train on ≤2016, validate on 2016–2023.

**Why this is interesting:** Treats the EDGAR → return relationship as a supervised learning problem, not just sentiment scoring. Would reveal whether filing language genuinely predicts price movement, not just whether it sounds positive or negative.

**Proposed module plan:**
- `module_01b` — FinBERT zero-shot sentiment (ProsusAI/finbert, no training)
- `module_01c` — Custom ML: TF-IDF or BERT embeddings → logistic classifier, trained on pre-2016 labeled 8-Ks, validated on 2016–2023
- `module_01d` — Claude API reasoning (was 01c)

**Decision needed:** Confirm this structure before building 01b so the architecture is locked in.

---
