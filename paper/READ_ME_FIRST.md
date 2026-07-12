# READ ME FIRST — how to read this project

A 1-page orientation. Read in this order; stop whenever you have what you need.

> **In a hurry?** `paper/SYSTEM_OVERVIEW.md` is a 10-minute visual walkthrough (flowcharts +
> module inventory + scoreboard) that stands on its own before any of the below.

## Reading order

1. **`paper/executive_summary.md`** — one page, plain English, no jargon. The whole story in 4 findings.
2. **`paper/handout.md`** — one page with the master scoreboard table + the crisis-test numbers.
3. **`paper/full_paper.md`** — the full manuscript (~13,000 words). LaTeX build in `paper/latex/`
   (see `paper/COMPILE_INSTRUCTIONS.md` to get a PDF via Overleaf).
4. **`paper/supplements/`** — per-session deep dives for everything after the manuscript:
   `session_12` (alt-data + stat-arb), `session_13` (pre-registered variants), `session_14`
   (champion stack + live deployment), `session_16` (tiered LLM sentiment).
5. **`RESEARCH_NOTES_INDEX.md` → `RESEARCH_NOTES.md`** — the full findings ledger (F01–F80).
6. **`PROJECT_STATE.md`** (repo root) — directory map + how to run the live trader / a backtest.

## The 3 headline findings

1. **On SEC filings, the edge is counting, not reading.** Six text methods (keywords, FinBERT×2,
   DistilBERT, TF-IDF, Claude) all converge to the same GE drawdown reduction — the protection is a
   filing-*frequency* detector, not sentiment. No ML/LLM method beat the keyword baseline.
2. **High-frequency intraday trading dies to its own transaction costs.** Every minute-bar pattern
   collapses (−66% to −100%) once realistic costs apply; frequency, not direction, decides.
3. **Naive 1/N diversification is hard to beat.** Equal-weighting two simple signals gave the best
   risk-adjusted result and held up out-of-sample — and across 7 pre-registered portfolio variants +
   a champion stack, **nothing beats 1/N out-of-sample** (White's Reality Check).

## The honest framing (please keep this in mind)

This is a **negative-results + methodology** project, and that is the contribution. The marketed
sources of edge did **not** beat simple baselines. The one durable effect is **drawdown reduction**
from the EDGAR filing-frequency detector — a *seatbelt, not a money-printer* — and the 2024–2026
hold-out was a calm bull market that never needed one. The rigor (adversarial review, multiple-
comparison correction, pre-registration, out-of-sample hold-out) is what makes the negative result
trustworthy. Nothing here claims a profitable strategy; everything is paper-trading only.
