# DECISIONS.md — trading-bot-research

The design decisions that shape everything else, in rough order of leverage. Each entry:
what was decided, why, what was rejected, and what evidence would reverse it. New
reversals require a boss (human/planner) decision and a note here.

(Adopted into the repo 2026-07-12 from the planner's 2026-07-11 draft, corrected against
`docs/VERIFICATION.md`. Planner original archived at `docs/planner_2026-07-11/`.)

## D1 — Rigor protocol over performance chasing

**Decision:** Frozen `BacktestEngine` defaults (100k / 0.001 commission / 0.0005 slippage),
`.shift(1)` on all signals, a 2024+ hold-out touched exactly once per pre-registered
design, White's Reality Check on winners, and a random-signal Monte Carlo control.
**Rationale:** Overfitting is the default failure mode of retail quant research. This
protocol is the only reason the project's null result is credible and publishable — the
machinery caught the team's own false positives at least twice (capital-manager variant,
qwen3 selection caveat).
**Rejected:** Iterative OOS peeking; per-strategy parameter tuning; "just one more look."
**Reverses if:** A genuinely fresh hold-out accrues (e.g., the live forward-test window
matures) and a new pre-registered evaluation is designed for it. The protocol itself
should essentially never reverse.

## D2 — Live default = champion stack (risk shape), not Combo1 (best OOS return)

**Decision:** The deployed book is the champion stack — lowest max drawdown (−18.3%)
across every tested config — with Combo1 (momentum-SPY + EDGAR-GE, best OOS return)
available only behind `--book combo1`.
**Rationale:** After multiple-comparison correction nothing beats buy-and-hold OOS, so the
only measurable, defensible live edge is drawdown reduction. Capital preservation is the
honest objective; it's labeled that way in HANDOFF, the runner docstring, and F72.
**Rejected:** Defaulting to Combo1 (optimizes a return edge the audit says isn't real).
**Reverses if:** A strategy beats B&H OOS after correction on fresh data, or the owner
explicitly changes the objective from preservation to growth-with-drawdown.

## D3 — Simple baselines are the champions (keywords beat ML; 1/N beats allocators)

**Decision:** EDGAR keyword filing-frequency detection (module 01a) is the production
long-term signal; equal-weight 1/N is the production allocator.
**Rationale:** Four NLP methods (keywords, two FinBERT variants, DistilBERT, TF-IDF)
converged on the identical −57.1% GE drawdown reduction — the signal is filing
*frequency*, not language (F09/F12). Fine-tuned/from-scratch models lost to keywords at
this data size. Kelly, risk-parity, and capital_manager v1–v9 all failed OOS vs 1/N (F70).
**Rejected:** FinBERT fine-tune, DistilBERT from scratch, learned meta-allocators as
production defaults.
**Reverses if:** 10–100× more labeled data materializes, or any allocator beats 1/N OOS
after correction.

## D4 — Tiered LLM routing: local → Gemini → Claude

**Decision:** One swappable client interface; bulk sentiment goes to a local Ollama model
($0), reasoning/final synthesis to Claude. Tier is configurable per call; the Claude path
must keep working. (A Gemini Flash cheap-API middle tier is part of this design but was
never built — no `gemini_client.py`, no `GOOGLE_API_KEY`; it was priced in the F80 cost
comparison only. Building it is gated work, BACKLOG T22.)
**Rationale:** The F80 benchmark showed **every** model — local and Claude — scores
sentiment at chance (0.46–0.51 directional accuracy). Paying per-token for accuracy that
doesn't exist is irrational; local models are free and reliable enough for bulk work.
**Rejected:** Claude-only (cost), fine-tuning a local model (F12 wall), selecting the bulk
model by "accuracy" (no real accuracy differences to select on).
**Reverses if:** Any model demonstrably beats chance on the labeled set, or bulk volume
stops mattering.

## D5 — Parquet-only caches + commit-per-step, repo as source of truth

**Decision:** Every cache is Parquet; commit + push after every module/sub-agent return
with `"W<n>.<step>: <what> [key metric]"`; no batched pushes.
**Rationale:** Sessions run 12–20 hours unattended and the environment kills background
jobs at ~3 minutes — crash-safety and resumability are survival requirements. The commit
log doubles as the experiment log.
**Rejected:** CSV/pickle caches; end-of-session commits.
**Reverses if:** Effectively never; at most, repo size forces LFS/cloud archiving for data.

## D6 — Autonomy protocol for the coder (GO MODE + anti-rogue guardrails)

**Decision:** The coder runs whole sessions without approval pauses. Ambiguity → pick the
standard option and document. Blockers → commit, log, continue. Explicit guardrails: no
new scope, no filesystem wandering outside the repo, no fabrication, no rewriting paper
conclusions during packaging, no untested credential-blocked scaffolds.
**Rationale:** The owner is a student with limited hours; long autonomous runs are the only
way this ships. The guardrails exist because S12/S13 produced a pile of untested blocked
scaffolds, and an adversarial-review pass caught a real factual error — trust the protocol,
not the vibes.
**Rejected:** Step-by-step approval (too slow); unconstrained autonomy (demonstrated drift).
**Reverses if:** The coder model changes materially, or stakes rise (real money would
reintroduce approval gates).

## D7 — Paper trading only

**Decision:** Alpaca paper account exclusively; the live system is a forward test of the
capital-preservation book, not an income attempt.
**Rationale:** The research's own conclusion is that no return edge survived testing —
there is no evidentiary basis to risk real capital, and honest framing is the project's
core asset.
**Rejected:** A small real-money account "to make it real."
**Reverses if:** An edge survives correction on truly fresh data AND the owner (boss)
explicitly signs off — never a coder decision.

## D8 — Ship the honest null as the contribution

**Decision:** The paper's thesis is "marketed sources of trading edge do not beat simple
baselines when tested fairly; EDGAR reduces drawdown; 1/N is hard to beat," targeted at
arXiv q-fin, ICAIF / ML4Finance-style venues, and as a college-application research
supplement — rather than delaying publication to hunt a positive result.
**Rationale:** Sixteen sessions and ~80 findings converged on the same answer; a rigorous
null with pre-registration and correction is rarer and more credible than another
in-sample "edge." It is also the strongest honest evidence of research ability.
**Rejected:** Keep adding data sources until something "works."
**Reverses if:** A robust positive result emerges (reframe, don't bury), or a target venue
requires restructuring.

## D9 — Accept and document free-tier data substitutions

**Decision:** WSJ (paywalled) → GDELT aggregation; "full web scrape" → cached GDELT/NYT +
TF-IDF; Reddit history via academic archives (ArcticShift/Pushshift mirrors, legality
noted); Instagram/TikTok dropped (blocked); StockTwits history skipped (paid archive).
Each substitution is recorded as a limitation, not hidden.
**Rationale:** Feasibility on a student budget, without corrupting the paper's honesty.
**Rejected:** Paying for archives up front; pretending cached news equals a web scrape.
**Reverses if:** Budget appears (e.g., the $1k Anthropic researcher credits or a paid
StockTwits/WSJ archive), making the real sources worth re-testing.
