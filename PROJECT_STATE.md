# PROJECT_STATE — Trading Bot Research (current state)

One-page orientation. Supersedes scattered notes; links rather than duplicates.

## What this is

A modular, **single-engine** backtesting framework that compares trading strategies *fairly*
(one identical `BacktestEngine`: $100k, 0.1% commission, 0.05% slippage, strict no-look-ahead,
2024+ hold-out guard) to test which marketed sources of edge actually beat simple baselines —
plus an Alpaca **paper-trading** deployment of the best book. Paper/simulation only; no real money.

## Honest headline result

**No strategy robustly beats simple baselines.** The one durable effect is *drawdown reduction*
from an EDGAR filing-frequency detector (not sentiment). High-frequency intraday signals die to a
transaction-cost wall. **Naive 1/N diversification is hard to beat** — no capital-manager variant
or champion stack beats it out-of-sample (White's Reality Check). Findings F01–F83 (F81–F83, Sept 2026:
module_01b's FinBERT leg was inert — all scores 0.0 — and neither more compute, the real EX-99
exhibit text, nor retraining 01c on the filing body creates a signal; the EDGAR edge is filing
frequency only); the value is
the breadth + rigor of the negative result (adversarial review, multiple-comparison correction,
pre-registration, out-of-sample hold-out).

## Directory map

| Path | What |
|---|---|
| `modules/` | engine, loaders, strategies, agents, live trader (see `modules/README.md`) |
| `modules/live/` | live paper trader (`daily_runner.py`), executor, notifier, dashboard |
| `modules/llm/` | tiered sentiment router (local bulk tier + Claude reasoning tier, F80) |
| `results/*.json` | per-module / per-experiment backtest outputs |
| `RESEARCH_NOTES.md` + `RESEARCH_NOTES_INDEX.md` | findings ledger F01–F83 + index |
| `paper/` | `full_paper.md` (manuscript), `latex/` (arXiv build), `supplements/` (per session), pre-registrations |
| `run_*.py` / `fetch_*.py` / `build_*.py` | experiment + data drivers |
| `HANDOFF.md` | verified current state (top) + session-by-session ledger + open blockers |
| `AUDIT_2026-09-16.md` · `experiments/ml_replay/` · `tests/` | T25 code audit · event-driven FinBERT replay (F81/F82) · regression tests for the T25/T26 fixes (`modules/edgar_text.py` = body-text helper, F83) |
| `CLAUDE.md` · `DECISIONS.md` · `BACKLOG.md` | coder standing context · design decisions D1–D9 · task packets T01–T24 |
| `docs/` | `VERIFICATION.md` (doc-vs-repo audit), `SECRETS_AUDIT.md`, `planner_2026-07-11/` (originals) |
| `GAPS.md` | ranked missing / stale / unverified list (2026-07-12) |
| `data/` (gitignored: `intraday/`, raw news) · `models/` · `venv/` | caches / weights / env — inventory + provenance in `data/MANIFEST.md` (T12) |

## Reproducibility / environment (T10–T11)

`scripts/smoke_test.py` re-runs 3 canonical in-sample backtests (02a/SPY, 01a/GE, champion stack
v9) and asserts they match stored `results/*.json` — all reproduce **exactly** (|d|=0.0000).
`requirements.txt` (T11) is pinned to the working venv, pruned to actually-imported packages
(torch installed separately — see the file's torch note). **Fresh-venv check (2026-07-12):** a
clean venv installed from the core `requirements.txt` subset runs `scripts/smoke_test.py` to a
full PASS, confirming the pin is sufficient (the smoke/backtest/live paths need no torch).

## How to run

**Live paper trader** (once per market day; reuses backtest signal code, never re-implements it):
```
venv\Scripts\python -m modules.live.daily_runner --book combo1 --dry-run      # preview signals, no orders
venv\Scripts\python -m modules.live.daily_runner --book champion              # submit to Alpaca paper
```
`--book champion` = champion stack v9 (lowest OOS drawdown −18.3% but lowest OOS return, F72);
`--book combo1` = 50% 02a-SPY + 50% 01a-GE (best study strategy). Needs `ALPACA_KEY/SECRET` in `.env`.

**A backtest** (examples; all use the locked engine):
```
venv\Scripts\python run_capital_manager.py        # portfolio of sleeves vs 1/N / risk-parity / Kelly
venv\Scripts\python run_champion_stack.py         # champion stack in-sample
venv\Scripts\python run_module_02.py              # a single strategy module
```

**Tiered LLM sentiment** (F80): `modules/llm/tiered.py` — `bulk_score()` routes to a free local
model (default `hermes3:8b` since T04 2026-07-12, flipped from qwen3:8b for bulk throughput) on
the cuda:1 Ollama server (:11435); `cross_validate()` adds Claude. (Gemini tier: cost-priced in
F80 only, never built/accuracy-tested.)

## Where to read the results

Start with `paper/READ_ME_FIRST.md` → `paper/executive_summary.md` → `paper/handout.md` →
`paper/full_paper.md` → `paper/supplements/`. Findings index: `RESEARCH_NOTES_INDEX.md`.

## Known doc gaps — findings integrity (single authoritative note; P2.2 + T03 re-verified 2026-07-12)

Cross-checked every Finding number + `results/*.json` referenced in HANDOFF / index / supplements /
paper against `RESEARCH_NOTES.md` and disk. **All findings F1–F72 + F80 are documented; no results
were missing or fabricated.** This is the one place the numbering gap and cosmetic items are
recorded. Only cosmetic items:

- **Finding-number jump F72 → F80 — the authoritative explanation.** F73–F79 were **reserved for
  Session 15 (prediction markets), which NEVER RAN** (no module, no commits, no supplement, no
  results — confirmed in `docs/VERIFICATION.md` #14 and T23 closure below). No document, index
  entry, or paper sentence references F73–F79. The paper/handout phrase "~80 findings" refers to
  the highest finding number (F80), not a count; the actual count of assigned numbers is 73.
  Harmless numbering gap, explained here once.
- **T03 re-verification (2026-07-12):** after the T04 model flip and doc consolidation, re-swept
  every doc + the paper + LaTeX. **Gemini is correctly described everywhere as cost-priced-only /
  designed-but-never-built — it was NEVER accuracy-tested;** the main manuscript and LaTeX contain
  no Gemini claim at all (F80 lives only in the S16 supplement). Corrected stale doc text where the
  T04 flip had left "default qwen3:8b" (HANDOFF current-state, PROJECT_STATE, index title) — the F80
  finding *body* was left intact with an appended addendum, not rewritten. No fabricated or
  renumbered findings.
- **`results/llm_bench_preds.json`** (cited in F80) is intentionally absent — a transient
  intermediate; the agreement it fed is already persisted in `results/llm_sentiment_benchmark.json`
  (documented in F80).
- **`results/module_36-42.json`** (F53–59) is shorthand for the seven real files
  `results/module_36.json` … `module_42.json` (all present), not a literal path.
- **F26–28, F32, F44–46** (Session-12 blocked social/scaffold modules) are documented in aggregate
  in the Session-12 section header (`Findings 26–52`) and `paper/supplements/session_12_findings.md`
  scoreboard, rather than as individual `### Finding N` headers — covered, not missing.

## T22 (S14 W2/W3 Google/Reddit/YouTube/Gemini pipeline) — CLOSED (human decision, 2026-07-12)

These components were **never built**. The T01 audit found no `gemini_client.py` and confirmed
`.env` only ever held `ANTHROPIC_API_KEY` + `ALPACA_KEY`/`SECRET` — no Google, Reddit, or YouTube
keys. The Gemini tier was cost-priced in F80 only (never coded/accuracy-tested). With nothing on
disk to smoke-test, the human closed T22 rather than executing it, and the components are **not to
be built** (out of scope per D8). See `docs/VERIFICATION.md` #11/#15, `docs/BACKLOG_STATUS.md`.

## Session 15 — CLOSED as out-of-scope (human decision, 2026-07-12, BACKLOG T23)

Session 15 (prediction markets — a Polymarket/Kalshi lead-lag test, findings F73–F79 reserved)
**never ran**: no module, no commits, no supplement, no results exist (verified in
`docs/VERIFICATION.md` #14). Because there was **no sunk work to salvage**, the T23 option to
execute a minimum-viable pre-registered test had no basis, and the project owner has **formally
closed Session 15 as out-of-scope for v1.0**. Rationale (per D8): the science is settled across
15 executed sessions — the priority is packaging the honest null and running the live forward
test, not opening a new data domain. Prediction-markets tracking remains a *possible future
candidate* (in the same spirit as the S17 insider-tracking candidate), but is **not** part of the
current scope and holds no reserved finding numbers going forward. **This closes the T23 gate;**
it is no longer an open decision.
