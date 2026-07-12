# Anthropic External Researcher Access Program — Application

**STATUS: READY-TO-SEND** (Neil to send; nothing here is auto-submitted). Plain-text email version:
`paper/EXTERNAL_RESEARCHER_APPLICATION_EMAIL.txt`.

*Uses only real, committed findings. Paper-trading / simulation research only — no real-money
trading, no live brokerage execution.*

---

**Applicant:** Neil Gupta — independent researcher (high-school student).
**Contact:** neilgupta999@gmail.com
**Project:** A single-engine, no-look-ahead comparison of marketed trading-signal sources — and an
LLM-in-the-loop research methodology.
**Code/data:** https://github.com/ngroborocks/trading-bot-research (reproducible; `results/*.json`).

## What the project is

A modular backtesting framework that asks one question honestly: *of the things claimed to give a
stock-trading edge — ML/LLM sentiment, multi-source news, high-frequency intraday signals,
autonomous LLM agents, "optimized" portfolio allocation — which actually beat simple baselines when
tested fairly?* Every strategy runs through **one identical engine** (\$100k, 0.1% commission, 0.05%
slippage, every signal lagged one bar, a strict 2024+ hold-out untouched during development). The
result is **documented findings F01–F72 + F80** (~80 numbered experiments) and a mostly
**negative, methodologically rigorous** answer — which is the contribution.

## Headline findings (all reproducible)

- **On SEC filings, the edge is counting, not reading.** Six text methods — keywords, FinBERT (×2),
  DistilBERT, TF-IDF, and **Claude** reasoning over each 8-K — converge to the *same* drawdown
  reduction; the protection is a filing-*frequency* detector, not sentiment. No ML/LLM method beat
  the keyword baseline.
- **High-frequency intraday trading dies to its own transaction costs** (−66% to −100% once realistic
  costs apply; frequency, not direction, decides).
- **Naive 1/N diversification is hard to beat:** across 7 *pre-registered* capital-manager variants
  and a best-of-category "champion stack," **nothing beats equal-weight out-of-sample** (White's
  Reality Check p ≈ 0.92–0.97).

## Methodology + rigor (why this is careful work)

Single locked engine for fair comparison; strict no-look-ahead and a true out-of-sample hold-out;
an **external LLM-adversarial-review** loop (a `claude-sonnet-4-6` "skeptical reviewer" that raised
41 issues against the manuscript); **multiple-comparison correction** (White's Reality Check via
stationary block bootstrap); and **pre-registration** — variant designs committed to git *before*
the out-of-sample test, which on one occasion dissolved a tempting in-sample "winner." The champion
stack is forward-tested on a live Alpaca **paper** account. An internal read-only validity audit
(`docs/ARCHITECTURE_AND_VALIDITY_CHECK.md`) separately confirmed the null is a *real* result, not a
backtest artifact (no double-lag, realistic costs, cost-consistent benchmark, non-inverted signals).
The whole study reproduces from one command (`python scripts/smoke_test.py`).

## How Claude is already used here

- **EDGAR reasoning** (module 01c-iii): Claude reasons over each filing as one of six text scorers.
- **A six-agent decision layer**: Claude agents make trade decisions from news/price context.
- **A capital-manager reasoning mode**: Claude allocates across strategy sleeves with logged
  chain-of-thought.
- **A qualitative "Claude reads the crowd" narrative core** for social-media sentiment.
- **A tiered router** (Session 16): a free local model handles bulk per-document scoring; **Claude is
  the reasoning/synthesis tier**. (Benchmarked: local bulk scoring saves ~\$44 per 10k documents vs
  Claude, with Claude reserved for judgement.)

## Why API credits would help

Several Claude-dependent components are currently **bounded by cost**, not by design:

1. **Run the Claude capital-manager and agent layers at universe scale** (S&P 500), not just the
   3–8 names budget currently allows — to test whether the negative result holds market-wide.
2. **Scale the LLM-adversarial-review loop** into a standing, multi-perspective referee over every
   finding (correctness / data-snooping / reproducibility lenses) — a reusable rigor tool.
3. **Forward qualitative social-narrative analysis** (Claude reads Reddit/StockTwits/YouTube crowd
   theses) once forward data accumulates — currently scaffolded, gated on cost + credentials.
4. **Expand the pre-registered credit-event universe** with Claude filing-reasoning across many
   names to stress-test the one real (drawdown-reduction) effect.

Credits convert this from a budget-limited solo project into a thorough, market-scale, LLM-in-the-loop
study — with the same honest, negative-results-friendly standards that define it so far.

## Honest disclosure

This is a negative-results + methodology project; it does **not** claim a profitable strategy. All
trading is simulated / paper. Claude is used both as a studied object (a sentiment/agent scorer) and
as a research instrument (adversarial reviewer, reasoning tier) — disclosed throughout.
