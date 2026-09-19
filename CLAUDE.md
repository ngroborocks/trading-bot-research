# CLAUDE.md — trading-bot-research

Standing context for the terminal coding agent. Durable facts only — current state, open
items, and volatile details live in HANDOFF.md. If anything here conflicts with the repo,
the repo wins; update this file in the same commit. Design decisions: DECISIONS.md.
Task queue: BACKLOG.md. Audit of doc claims vs repo: docs/VERIFICATION.md.

Behavioral guidelines to reduce common LLM coding mistakes.
Tradeoff: These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding
Don't assume. Don't hide confusion. Surface tradeoffs.
Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them. Don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First
Minimum code that solves the problem. Nothing speculative.
- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.
- Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes
Touch only what you must. Clean up only your own mess.
When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it. Don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.
- The test: every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution
Define success criteria. Loop until verified.
Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
- [Step] → verify: [check]

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

## Project overview

A modular quantitative-trading research platform built across 15 executed autonomous Claude
Code sessions (numbered 1–16; Session 15, prediction markets, never ran): ~70+ strategy
variants (EDGAR filings, momentum, news/social sentiment, keyword extraction, intraday
technicals/patterns, stat-arb, alt-data, calendar/regime/cross-asset), a 6-specialist + meta
AI-agent layer, a portfolio engine with multiple allocators, a tiered LLM sentiment pipeline,
a live Alpaca **paper** trader, and a complete ~14k-word research paper. The settled
scientific result, produced with pre-registration, a single out-of-sample pass, and
multiple-comparison correction: **nothing beats buy-and-hold OOS; the EDGAR filing-frequency
signal is a genuine drawdown reducer (not a return generator); 1/N allocation is hard to
beat.** Findings F01–F72 + F80–F83 (F73–F79 never assigned). The project's purpose is rigor and
honest documentation first, capital preservation second, returns never assumed. Do not "fix"
the null result. F81–F82 (2026-09-17, T25): module_01b's FinBERT leg was inert (all cached scores
0.0; only the 8-K cover page was scored) and neither 20× more compute, the real EX-99 exhibit
text, nor retraining 01c on the filing body (F83, T26) creates a signal — the EDGAR edge is
filing frequency only. Text models must read `modules/edgar_text.filing_body(text)`, never raw
`full_text[:N]`.

## Environment & hardware

- Windows desktop. Repo: `C:\Users\NEILG\Documents\trading-bot-research`. Python 3.12.10
  in `venv\` (activate: `venv\Scripts\activate.bat` / PowerShell `Activate.ps1`).
- Git → GitHub `origin/main`. The repo is the source of truth at every checkpoint.
- GPUs: **RTX 5090 = Jarvis's** (a separate always-on assistant project) — never allocate,
  never disrupt. **RTX 4070 Ti 12GB (cuda:1) is this project's GPU** for training and local
  inference. A 3060 Ti lives in a separate HP Pavilion — out of scope, never touch.
- Local models via Ollama. For pinned runs use the dedicated server bound to cuda:1 with
  Vulkan off on port 11435 (`CUDA_VISIBLE_DEVICES=1 OLLAMA_VULKAN=0 OLLAMA_HOST=127.0.0.1:11435
  ollama serve`), leaving the 5090 free. No Ollama server runs by default — start it first.
- **The agent environment kills background processes at ~3 minutes.** Run long jobs as
  short foreground chunks, make them incremental/resumable, or hand the exact command to
  the human to run in their own PowerShell window.

## Stack & conventions

- Python 3.12, pandas + pyarrow. **All cached data is Parquet.** Never CSV/pickle for caches.
- Core libs: pandas, numpy, matplotlib, yfinance, torch (cuda:1), transformers, alpaca-py,
  anthropic. Add packages only when necessary and ask first.
- All backtests go through `BacktestEngine`. Defaults are frozen: `capital=100_000`,
  `commission=0.001` (0.1%), `slippage=0.0005` (0.05%). Never change between strategy runs.
- **Signals always `.shift(1)`** — no look-ahead, ever. Strategy functions receive only
  `data[:i+1]`, never the full DataFrame.
- Strategy code in `modules/` (numbered 01–4x, lettered submodules). Results to
  `results/*.json`. Every experiment gets a numbered Finding in `RESEARCH_NOTES.md`
  (indexed in `RESEARCH_NOTES_INDEX.md`). `master_comparison.json` is the scoreboard.
- LLM tiering (`modules/llm/tiered.py` + `local_client.py` / `claude_client.py`): local
  Ollama model for bulk sentiment, Claude for reasoning and final synthesis. A Gemini Flash
  cheap-API tier is designed but **not built** (no `gemini_client.py`, no `GOOGLE_API_KEY`).
  Local is additive and configurable — never break the Claude code path.
- Live trading in `modules/live/` (`daily_runner.py`, `alpaca_executor.py`, `notifier.py`).
  **Alpaca paper account only.**
- Secrets in `.env` at repo root — never committed, never echoed, `.env` stays in
  `.gitignore`. If a key appears anywhere in output or history, flag it for rotation.
  (Precedent: an NGC key leaked into HANDOFF.md history — see docs/SECRETS_AUDIT.md.)
- Commit + push after every module / sub-agent return / major step. Message format:
  `"W<n>.<step>: <what> [key metric]"` (or `"T<nn>: ..."` for BACKLOG packets). Never batch
  pushes — unless the human explicitly holds pushes for a session.
- Surgical changes: smallest diff that does the job, prefer config over code edits, no
  drive-by refactors, no new dependencies without noting why.

## Boss/coder routing

(Synthesized from the working pattern; human to confirm — see HANDOFF open items.)

- **Boss = the planner** (the claude.ai project chat, via the human). Owns scope, session
  design, scientific decisions (what to test, pre-registration designs), and go/no-go on
  anything touching hold-out data, live trading behavior, or spending money. Escalate to
  the boss for: new scope, real-money anything, deleting data, work outside the repo.
- **Coder = the Claude Code main thread.** Owns orchestration, sequencing, all writes to
  shared files (`RESEARCH_NOTES.md`, `HANDOFF.md`, `master_comparison.json`,
  `PROJECT_STATE.md`), and all git operations.
- **Sub-agents (Task tool)** for parallelizable, scoped packets only — independent
  backtests, per-section paper drafts, independent data fetches — each with explicit inputs
  and expected outputs. Never open-ended "do everything" sub-agents. Sub-agents never write
  shared files or run git; results return to the main thread.
- Ambiguity rule: pick the most standard, well-cited option, document the choice in
  `RESEARCH_NOTES.md`, proceed. Blocker rule: commit progress, log it under "Open
  Blockers" in `HANDOFF.md`, continue with the next unblocked task. Never fabricate,
  never idle-wait, never build untested credential-blocked scaffolds.
- Runtime LLM routing inside the pipeline mirrors this: bulk scoring → local model;
  reasoning/decisions → Claude (Gemini cheap-API tier planned, unbuilt).

## Key constraints (hard rules)

- Hold-out **2024+ data is untouchable** except a single pre-registered OOS pass per
  design. Pre-registration BEFORE OOS — non-negotiable. Ask before touching it.
  (`BacktestEngine` raises on data ≥ 2024-01-01.)
- Multiple-comparison correction (White's Reality Check) on any reported winner.
- Paper account only. Going live with real money is a human decision, never the coder's.
- No fabricated results, ever. Blocked ≠ done. Document data provenance honestly
  (e.g., Reddit historical = academic archives, with the legality note).
- Filesystem: every write stays under the repo root. Never touch Google Drive, OneDrive,
  Dropbox, system folders, or other user folders. Temp files via Python `tempfile`.
- Packaging/consolidation work never rewrites paper findings or conclusions.

## Test / run commands

- Activate env: `venv\Scripts\activate.bat` · resume work: `git pull origin main` → `claude`
- Live daily run (manual): `venv\Scripts\python.exe -m modules.live.daily_runner`
  (champion stack v9 default = lowest OOS drawdown; `--book combo1` = best-OOS-return book;
  `--dry-run` computes targets without submitting).
- Scheduled task: `schtasks /query /tn "TradingBotDailyRunner"` — **registered and running**
  (weekdays 16:05 since 2026-06-30, interactive-logon only; missed runs are skipped by
  design, not fired late). Re-register from `modules\live\daily_runner_task.xml` if lost.
- **Standard reproducibility test (T10):** `venv\Scripts\python.exe scripts/smoke_test.py` —
  re-runs 3 canonical in-sample backtests (02a/SPY, 01a/GE, champion stack v9) and asserts they
  still match stored `results/*.json` (exit 0 = reproduces). ~50s; in-sample only, holdout
  untouched. Run before trusting any engine/strategy change.
- **T25/T26 regression tests:** `venv\Scripts\python.exe tests\test_<name>_t2x.py` (plain scripts, no
  pytest; each pins one audited bug — engine, 01b cache+device+body text, news_loader, features_loader
  look-ahead, trainer label map, run_ge, create_training_data). Run all of them alongside the smoke
  test before trusting an engine/loader/strategy change.
- **01c training:** `venv\Scripts\python.exe train_module_01c.py [base] [out_dir] [name]` (defaults:
  ProsusAI/finbert → `models/finbert_01c_v2`; ~2 min on the 4070 Ti), then
  `run_module_01c.py --no-claude` → `results/module_01c_v2.json`. The Claude scorer is paid: boss GO first.
- Module backtests: `venv\Scripts\python.exe run_module_XX.py` (e.g. `run_module_01c.py`);
  agent layer: `run_phase_c.py`; LLM benchmark: `run_llm_benchmark.py` (incremental +
  resumable — run in foreground chunks per the 3-minute rule; scoring loop is doc-level
  kill-safe via `scripts/chunked_run.py`, T14. **Caution:** running it with
  `results/llm_bench_preds.json` absent recomputes `_agreement_with_claude` from empty and wipes
  it — the benchmark is already complete, so don't re-run it without the preds file present).
- **Kill-timer-safe long jobs (T14):** `scripts/chunked_run.py` — `chunked_run(items, process,
  state_path, chunk_seconds=150)` runs a deterministic `process` over `items` in time-bounded,
  resumable chunks with a JSON state file (self-test: `python scripts/chunked_run.py --demo`).
  Use it for any job that risks the ~3-minute background kill.
- Paper: rebuild `paper/latex/arxiv_submission.zip` via `build_arxiv_zip.py`; compile on
  Overleaf per `paper/COMPILE_INSTRUCTIONS.md` (pdflatex is not installed locally — never
  fake a PDF).
- Orientation docs in-repo: `PROJECT_STATE.md` (one-page state), `HANDOFF.md` (current
  status + session ledger), `DECISIONS.md`, `BACKLOG.md`, `RESEARCH_NOTES.md` (+ index),
  `paper/READ_ME_FIRST.md`, `docs/VERIFICATION.md`.
