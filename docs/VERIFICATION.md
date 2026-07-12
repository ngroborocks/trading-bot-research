# VERIFICATION.md — ground-truth audit of the planner's [VERIFY-IN-REPO] tags

**Audit date:** 2026-07-12 (Sat). **Auditor:** Claude Code (Fable 5) session, repo `main` @ `b7c2721`.
**Scope:** every [VERIFY-IN-REPO] / known-unknown in the planner-authored `HANDOFF (2).md` (written 2026-07-11 from chat history only), checked against the repo, `schtasks`, `logs/live/*.json`, and a read-only Alpaca paper-account call. No code, findings, holdout data, or trading behavior touched.

**Verdict key:** CONFIRMED = planner statement matches disk/reality · DIVERGED = it doesn't (correct the doc) · UNVERIFIABLE = cannot be resolved from the repo (needs human).

| # | Item | Expected (planner) | Actual (repo/system) | Verdict | Evidence |
|---|------|--------------------|----------------------|---------|----------|
| 1 | Repo clean, HEAD == origin/main, all phases pushed | Clean and pushed | HEAD `b7c2721` == `origin/main`; tree clean **except** untracked: 4 planner docs + 7 live logs (see #6) | **CONFIRMED** (with caveat) | `git status`, `git rev-parse HEAD origin/main` |
| 2 | Human's final manual `git add -A` / commit / push happened | Unknown, confirm | **Did not happen.** Last commit `b7c2721` is 2026-06-29 03:24; everything created since (live logs 6/30–7/10, planner docs) is untracked | **DIVERGED** (planned step never done) | `git log -1 --format=%ci` |
| 3 | Claude Code CLI updated after final commit | Unknown, confirm | CLI 2.1.207; this session runs Claude Fable 5 (model family released after the last commit) — update happened | **CONFIRMED** | `claude --version`; session model |
| 4 | Live positions ≈ Jun-30 snapshot: 68 SPY held, SELL 9 queued toward 59 (43%), GE+AAPL flat | 68 SPY, SELL 9 open | Snapshot is stale: the SELL 9 filled by 6/30 (log shows 59 held). Account **now 58 SPY**, equity $101,569.69, one open SELL 1 (submitted 7/10, queues to Mon 7/13 open), GE+AAPL flat. Runner trues up toward target daily (59→58→57) — working as designed | **DIVERGED** (stale snapshot; system healthy) | `logs/live/daily_2026-06-30.json`, `daily_2026-07-10.json`, read-only Alpaca API call 2026-07-12 |
| 5 | `TradingBotDailyRunner` registration never confirmed; may be unregistered | Unknown / possibly absent | **Registered and running.** Weekdays 16:05, start date 6/30, task = `venv python -m modules.live.daily_runner --book champion`, Status Ready, Last Run 7/10 result 0, Next Run 7/13. Caveat: "Logon Mode: Interactive only" + `StartWhenAvailable=false` → runs are skipped if not logged on (7/1, 7/2 have no logs — see GAPS) | **CONFIRMED registered** | `schtasks /query /tn "TradingBotDailyRunner" /v` |
| 6 | ≥1 live log exists (`daily_2026-06-30.json`), possibly uncommitted | 1 log, maybe uncommitted | **7 untracked logs**: 6/30, 7/3, 7/6, 7/7, 7/8, 7/9, 7/10 — all `status:"ok"`. Only `2026-06-26.json` + `daily_2026-06-29.json` are tracked. No log policy exists (BACKLOG T08) | **CONFIRMED** (more than expected) | `git ls-files logs/live/`, `git status` |
| 7 | `paper/full_paper.md` ~13k words | ~13,000 words | 14,008 words | **CONFIRMED** (~14k) | `wc -w` |
| 8 | LaTeX compile-ready: 11 sections, 9 figures, cites resolve | 11 / 9 / resolve | 11 `.tex` section files; 9 `\begin{figure}` + 9 `\includegraphics` (8 unique assets, one reused); static verification per commit `ec7bfab` | **CONFIRMED** | `ls paper/latex/sections`, grep counts |
| 9 | `arxiv_submission.zip` built | Exists | `paper/latex/arxiv_submission.zip` present (regenerated in `ec7bfab`) | **CONFIRMED** | `ls paper/latex/` |
| 10 | Reading aids: `READ_ME_FIRST.md`, `executive_summary.md`, `handout.md`, `PROJECT_STATE.md`, `EXTERNAL_RESEARCHER_APPLICATION.md`, college-app supplement | All present | All present: first five in `paper/` / repo root; `paper/college_app_supplement/` has one-pager, extended abstract, research statement (md + tex) | **CONFIRMED** | `ls paper/`, `ls paper/college_app_supplement/` |
| 11 | LLM pipeline = `modules/llm/tiered.py` + `local_client.py` + **`gemini_client.py`** | 3 files incl. Gemini | `tiered.py` + `local_client.py` + **`claude_client.py`**. No `gemini_client.py` exists; Gemini was priced in the F80 comparison but **never run** (`GOOGLE_API_KEY` absent). Tiering is local↔Claude only | **DIVERGED** | `ls modules/llm/`, `modules/llm/README.md` |
| 12 | Bulk default still `qwen3:8b`; flip to hermes3/gemma2 not made | Flip pending | `DEFAULT_LOCAL_MODEL = os.getenv("LOCAL_SENTIMENT_MODEL", "qwen3:8b")` — flip not made (as of audit start; being done in this session's Step 4) | **CONFIRMED** | `modules/llm/tiered.py:22` |
| 13 | Benchmark used pinned Ollama server (cuda:1, Vulkan off, port 11435) | As stated | Matches code + README (`CUDA_VISIBLE_DEVICES=1 OLLAMA_VULKAN=0 OLLAMA_HOST=127.0.0.1:11435 ollama serve`). Note: no Ollama server was running at audit time (start it for any local inference) | **CONFIRMED** | `modules/llm/local_client.py`, `modules/llm/README.md`, `tasklist` |
| 14 | Session 15 (prediction markets, F75–F79): ran fully / partially / never? | Unknown | **Never ran.** No `modules/prediction_markets/` (or any prediction/polymarket/kalshi file), no `SESSION_15_PROMPT.md`, no S15 commits, no `paper/supplements/session_15_findings.md`, no F73–F79 anywhere in `RESEARCH_NOTES.md`. PROJECT_STATE.md already records F73–F79 as never assigned | **RESOLVED: never ran** | `find`, `git log --grep`, grep `RESEARCH_NOTES.md`, `ls paper/supplements/` |
| 15 | S14 W2/W3 (Reddit, YouTube, Gemini bulk, BigQuery GDELT): "keys were added, light them up" | Keys in `.env`, work maybe done | **Keys were never added.** `.env` contains exactly `ANTHROPIC_API_KEY`, `ALPACA_KEY`, `ALPACA_SECRET`. W2/W3 never executed; repo HANDOFF S14 records this as Open Blockers B14-google / B14-reddit / B14-youtube with unblock recipes. No untested scaffolds were built for them | **DIVERGED** (keys not added; work correctly not done) | `.env` key names (values not read), `HANDOFF.md` S14 blockers |
| 16 | Alpaca key rotation done; nothing credential-like ever hit the repo | Rotated; repo clean | Current keys are **valid and working** (read-only API call OK, prefix `PKTP…`). Whether they are the post-compromise regenerated pair is **unverifiable from the repo** — human must confirm against the Alpaca dashboard. Separately: **an NVIDIA NGC API key (`nvapi-9xpB…`, masked) IS committed** — in `HANDOFF.md` (lines ~293/396), entered history at Session-6 commits `7b4897a`/`2fb90fa`. So "nothing credential-like ever hit the repo" is false, though not for Alpaca/Anthropic | **DIVERGED** (NGC key in repo + history; Alpaca rotation UNVERIFIABLE) | read-only Alpaca call; `git log -S "nvapi-"`; full sweep in `docs/SECRETS_AUDIT.md` |
| 17 | "16 sessions, ~80 findings" | 16 / ~80 | Sessions numbered 1–16 but **S15 never ran** (15 executed sessions); findings are **F01–F72 + F80** (F73–F79 never assigned; some S12 findings documented in aggregate). "~80" is the highest number, not the count | **CONFIRMED with nuance** | `RESEARCH_NOTES_INDEX.md`, `PROJECT_STATE.md` known-gaps section |
| 18 | Boss/coder routing section reflects intended meaning | Synthesized from pattern | Not a repo fact — needs the human's confirmation (planner flagged this itself) | **UNVERIFIABLE (human)** | — |

## Corrections applied to the adopted docs (Step 2)

Per BACKLOG T02, DIVERGED items are corrected **in the docs only** (never code, never findings):
- #2/#6 → HANDOFF live-status section states logs 6/30–7/10 were untracked until this consolidation.
- #4 → HANDOFF live snapshot updated to the 2026-07-12 verified state (58 SPY, SELL 1 open, GE/AAPL flat).
- #5 → scheduled-task status changed from "unconfirmed" to "registered, running since 6/30, interactive-only caveat".
- #11 → `gemini_client.py` → `claude_client.py` everywhere; Gemini marked designed-but-never-run.
- #15 → "keys were added" corrected to "keys were never added" (matches S14 Open Blockers).
- #16 → NGC key leak recorded in `docs/SECRETS_AUDIT.md`; rotation of NGC key + human confirmation of Alpaca rotation listed in GAPS.md.

## Not verified here (out of scope / gated)

- S14 W2/W3 pipeline smoke tests (BACKLOG T22 — GATED, may spend quota).
- Session 15 close-or-finish decision (T23 — GATED, human choice).
- Findings-vs-results full cross-check (T03) — PROJECT_STATE.md's P2.2 integrity check already covers F01–F80 and found only cosmetic gaps; not re-run.
- 2024+ holdout untouched throughout, per hard rule.
