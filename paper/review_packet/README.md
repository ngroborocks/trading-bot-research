# Review packet — Modular Backtesting of Trading Signals

For a markets-literate reviewer (teacher / lab PI). The ask: **attack the null result** — is it
real, or an artifact of how it was tested? Five specific questions in `REVIEWER_QUESTIONS.md`.

## What this is (one paragraph)

A single-engine, no-look-ahead comparison of marketed sources of trading edge (ML/LLM sentiment,
multi-source news, intraday signals, LLM agents, "optimized" allocation) against simple baselines,
with pre-registration, a single 2024+ out-of-sample pass, and White's Reality Check. **Result: a
null** — nothing robustly beats buy-and-hold OOS after multiple-comparison correction; the durable
effects are *risk reducers* (EDGAR filing-frequency cuts GE drawdown −85.5%→−57.1%; naive 1/N beats
every engineered allocator OOS). Paper-trading only.

## Reading order (canonical files, in the repo)

1. `../executive_summary.md` — one page, plain English.
2. `../handout.md` — one-page scoreboard + the crisis-test numbers.
3. `../SYSTEM_OVERVIEW.md` — 10-minute visual walkthrough (flowcharts + module inventory).
4. `../full_paper.md` — full manuscript (~14k words). **PDF pending** (no local `pdflatex`;
   build via Overleaf per `../COMPILE_INSTRUCTIONS.md`; sources in `../latex/`). Until then,
   `full_paper.md` is the review copy.
5. `../../RESEARCH_NOTES.md` (+ index) — the F01–F80 findings ledger.
6. `../../docs/ARCHITECTURE_AND_VALIDITY_CHECK.md` — an internal read-only audit of backtest
   validity (relevant to Q1/Q4 below).

## How to reproduce (≈1 minute)

- Environment: `python -m venv venv && venv\Scripts\pip install -r ../../requirements.txt`
  (a fresh core install is verified to run the smoke suite; torch is only for the ML sleeves —
  see the file's torch note).
- **One-command reproduction:** `venv\Scripts\python scripts/smoke_test.py` (from repo root) —
  re-runs 3 canonical in-sample backtests (02a/SPY, 01a/GE, champion stack v9) and asserts they
  match the stored `results/*.json` (they reproduce exactly). In-sample only; the 2024+ holdout
  is enforced by the engine.
- Every headline number traces to a `results/*.json` and a numbered Finding; the mapping is in
  `../READING_CHECKLIST.md`.

## Contents of this folder

- `README.md` — this file.
- `REVIEWER_QUESTIONS.md` — the 5 specific questions we want attacked.

*(Canonical artifacts are linked, not copied, so the reviewer always sees the current version and
nothing drifts. If a standalone bundle is needed for email, attach the compiled PDF once T16 is
done plus these two files.)*
