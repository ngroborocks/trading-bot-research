# CLAUDE.md — trading-bot-research

Standing context for the terminal coding agent. Durable facts only — current state, open
items, and volatile details live in HANDOFF.md. If anything here conflicts with the repo,
the repo wins; update this file in the same commit.

## Project overview

A modular quantitative-trading research platform built across 16 autonomous Claude Code
sessions: ~70+ strategy variants (EDGAR filings, momentum, news/social sentiment, keyword
extraction, intraday technicals/patterns, stat-arb, alt-data, calendar/regime/cross-asset),
a 6-specialist + meta AI-agent layer, a portfolio engine with multiple allocators, a tiered
LLM sentiment pipeline, a live Alpaca **paper** trader, and a complete ~13k-word research
paper. The settled scientific result, produced with pre-registration, a single out-of-sample
pass, and multiple-comparison correction: **nothing beats buy-and-hold OOS; the EDGAR
filing-frequency signal is a genuine drawdown reducer (not a return generator); 1/N
allocation is hard to beat.** The project's purpose is rigor and honest documentation first,
capital preservation second, returns never assumed. Do not "fix" the null result.

## Environment & hardware

- Windows desktop. Repo: `C:\Users\NEILG\Documents\trading-bot-research`. Python 3.12.10
  in `venv\` (activate: `venv\Scripts\activate.bat` / PowerShell `Activate.ps1`).
- Git → GitHub `origin/main`. The repo is the source of truth at every checkpoint.
- GPUs: **RTX 5090 = Jarvis's** (a separate always-on assistant project) — never allocate,
  never disrupt. **RTX 4070 Ti 12GB (cuda:1) is this project's GPU** for training and local
  inference. A 3060 Ti lives in a separate HP Pavilion — out of scope, never touch.
- Local models via Ollama. For pinned runs use the dedicated server bound to cuda:1 with
  Vulkan off on port 11435, leaving the 5090 free.
- **The agent environment kills background processes at ~3 minutes.** Run long jobs as
  short foreground chunks, make them incremental/resumable, or hand the exact command to
  the human to run in their own PowerShell window.

## Stack & conventions

- Python 3.12, pandas + pyarrow. **All cached data is Parquet.** Never CSV/pickle for caches.
- All backtests go through `BacktestEngine`. Defaults are frozen: `capital=100_000`,
  `commission=0.001`, `slippage=0.0005`. Never change defaults.
- **Signals always `.shift(1)`** — no look-ahead, ever.
- Strategy code in `modules/` (numbered 01–4x, lettered submodules). Results to
  `results/*.json`. Every experiment gets a numbered Finding in `RESEARCH_NOTES.md`
  (indexed in `RESEARCH_NOTES_INDEX.md`). `master_comparison.json` is the scoreboard.
- LLM tiering (`modules/llm/tiered.py` + `local_client.py` / `gemini_client.py`): local
  Ollama model for bulk sentiment, Gemini Flash for cheap API bulk, Claude (with prompt
  caching) for reasoning and final synthesis. Local is additive and configurable — never
  break the Claude/Gemini code paths.
- Live trading in `modules/live/` (`daily_runner.py`, `alpaca_executor.py`, `notifier.py`).
  **Alpaca paper account only.**
- Secrets in `.env` at repo root — never committed, never echoed, `.env` stays in
  `.gitignore`. If a key appears anywhere in output or history, flag it for rotation.
- Commit + push after every module / sub-agent return / major step. Message format:
  `"W<n>.<step>: <what> [key metric]"`. Never batch pushes.
- Surgical changes: smallest diff that does the job, prefer config over code edits, no
  drive-by refactors, no new dependencies without noting why.

## Boss/coder routing

- **Boss = the planner** (the claude.ai project chat, via the human). Owns scope, session
  design, scientific decisions (what to test, pre-registration designs), and go/no-go on
  anything touching hold-out data, live trading behavior, or spending money. Escalate to
  the boss for: new scope, real-money anything, deleting data, work outside the repo.
- **Coder = the Claude Code main thread** (Opus-class). Owns orchestration, sequencing,
  all writes to shared files (`RESEARCH_NOTES.md`, `HANDOFF.md`, `master_comparison.json`,
  `PROJECT_STATE.md`), and all git operations.
- **Sub-agents (Task tool, Sonnet-class)** for parallelizable, scoped packets only —
  independent backtests, per-section paper drafts, independent data fetches — each with
  explicit inputs and expected outputs. Never open-ended "do everything" sub-agents.
  Sub-agents never write shared files or run git; results return to the main thread.
- Ambiguity rule: pick the most standard, well-cited option, document the choice in
  `RESEARCH_NOTES.md`, proceed. Blocker rule: commit progress, log it under "Open
  Blockers" in `HANDOFF.md`, continue with the next unblocked task. Never fabricate,
  never idle-wait, never build untested credential-blocked scaffolds.
- Runtime LLM routing inside the pipeline mirrors this: bulk scoring → local model;
  cheap API bulk → Gemini Flash; reasoning/decisions → Claude.

## Key constraints (hard rules)

- Hold-out **2024+ data is untouchable** except a single pre-registered OOS pass per
  design. Pre-registration BEFORE OOS — non-negotiable.
- Multiple-comparison correction (White's Reality Check) on any reported winner.
- Paper account only. Going live with real money is a human decision, never the coder's.
- No fabricated results, ever. Blocked ≠ done. Document data provenance honestly
  (e.g., Reddit historical = academic archives, with the legality note).
- Filesystem: every write stays under the repo root. Never touch Google Drive, OneDrive,
  Dropbox, system folders, or other user folders. Temp files via Python `tempfile`.
- Packaging/consolidation work never rewrites paper findings or conclusions.

## Test / run commands

(Names below reflect session history — if any mismatch the repo, trust the repo and fix this file.)

- Activate env: `venv\Scripts\activate.bat` · resume work: `git pull origin main` → `claude`
- Live daily run (manual): `python modules/live/daily_runner.py` — champion stack is the
  default book; `--book combo1` selects the best-OOS-return book.
- Scheduled task: `schtasks /query /tn "TradingBotDailyRunner"` (weekdays 16:05; register
  from `modules\live\daily_runner_task.xml`).
- Module backtests: `python run_module_XX.py` (e.g. `run_module_01c.py`); agent layer:
  `python run_phase_c.py`; LLM benchmark: `python run_llm_benchmark.py` (incremental +
  resumable — run in foreground chunks per the 3-minute rule).
- Paper: rebuild `paper/latex/arxiv_submission.zip` via `build_arxiv_zip.py`; compile on
  Overleaf (pdflatex is not installed locally — never fake a PDF).
- Orientation docs in-repo: `PROJECT_STATE.md`, `HANDOFF.md`, `RESEARCH_NOTES.md` (+ index),
  `paper/READ_ME_FIRST.md`.
