# HANDOFF.md — trading-bot-research

Written by the planner on 2026-07-11 from conversation history only — the planner cannot
see the repo. Every assumption about on-disk state is tagged **[VERIFY-IN-REPO]**; BACKLOG
T01 exists to resolve all of them.

## Where the project stands

The build is complete through **Session 16 + a consolidation pass**. The coder reported:
repo clean, HEAD == origin/main, all phases committed and pushed [VERIFY-IN-REPO — the
human also planned a final manual `git add -A` / commit / push and a Claude Code CLI
update afterward; confirm both happened].

**Science (settled):** 16 sessions, ~80 findings. Nothing beats buy-and-hold OOS after
White's Reality Check; every sentiment method — keywords, FinBERT, DistilBERT, TF-IDF,
Claude, Gemini, and four local models — scores at chance (0.46–0.51 directional accuracy,
F80); EDGAR filing-frequency is a real drawdown reducer (−57.1% GE max DD); 1/N beats all
engineered allocators OOS. The 2024+ holdout is **spent** (single pre-registered pass) —
no strategy work may touch it again.

**Live system:** Champion stack (lowest-DD book, −18.3%) is the live default on the Alpaca
paper account; `--book combo1` holds the best-OOS-return book. Around Jun 30 the account
held 68 SPY with SELL 9 queued toward the champion book (59 SPY / 43%), GE + AAPL flat on
EDGAR risk-off [VERIFY-IN-REPO / VERIFY-IN-ALPACA — 11 days of daily runs may have executed
since, or zero if the scheduled task was never registered]. The scheduled task
`TradingBotDailyRunner` (weekdays 16:05, from `modules\live\daily_runner_task.xml`) was
instructed in the S14 carryover but registration was never confirmed [VERIFY-IN-REPO via
`schtasks /query`]. At least one live log exists (`logs/live/daily_2026-06-30.json`),
possibly uncommitted [VERIFY-IN-REPO].

**Paper:** `paper/full_paper.md` (~13k words), LaTeX verified compile-ready (11 sections,
9 figures, citations resolve) [VERIFY-IN-REPO], `arxiv_submission.zip` built
[VERIFY-IN-REPO]. **No PDF exists** — pdflatex isn't installed; Overleaf compile is the
path. Reading aids reported present: `paper/READ_ME_FIRST.md`, `executive_summary.md`,
`handout.md`, `PROJECT_STATE.md`, plus `EXTERNAL_RESEARCHER_APPLICATION.md` (drafted,
unsent) and college-app supplement docs from S11 [VERIFY-IN-REPO for each].

**LLM pipeline:** Tiered routing shipped in `modules/llm/tiered.py` (+ `local_client.py`,
`gemini_client.py`) [VERIFY-IN-REPO]. Bulk default is still `qwen3:8b` — selected by the
pre-stated rule but ~15–18× too slow (~18s/doc); the agreed flip to `hermes3:8b` or
`gemma2:9b` is one line and **has not been made** [VERIFY-IN-REPO]. Benchmarking used a
pinned Ollama server (cuda:1, Vulkan off, port 11435) to keep the 5090 free for Jarvis.

## Known unknowns (not confirmable from chat)

1. **Session 15 (prediction markets, F75–F79):** a full prompt existed and "sixteen
   sessions / eighty findings" was said, but no S15 results were ever quoted. Ran fully /
   partially / never? [VERIFY-IN-REPO — look for `modules/prediction_markets/` and F75–F79
   in RESEARCH_NOTES.md] → BACKLOG T03/T23.
2. **S14 W2/W3 (Reddit historical, YouTube API, Gemini bulk, BigQuery GDELT):** keys were
   added and the carryover said "light them up," but completion was never reported
   [VERIFY-IN-REPO] → T22.
3. **Alpaca key rotation:** a key pair was once pasted into chat and flagged as compromised
   with instructions to regenerate. Confirm current `.env` keys are the regenerated ones
   and nothing credential-like ever hit the repo → T13. (No key material appears in these
   planning files by design.)
4. **Coder model:** the human intended to update the Claude Code CLI after the final
   commit; which model the coder now runs is unknown. BACKLOG assumes an Opus-class coder
   per the boss's spec.

## Open items

- Flip `LOCAL_SENTIMENT_MODEL` qwen3 → hermes3/gemma2 (T04).
- Confirm/register the daily scheduled task; reconcile live positions (T05, T06).
- Compile the PDF on Overleaf (T16 — human step).
- Human, non-coding: read the paper (start `paper/READ_ME_FIRST.md`), send the
  researcher-credit application, get one markets-literate human to review (T17–T19 support
  these).
- Boss check: confirm the "boss/coder routing" section in CLAUDE.md matches your intended
  meaning (planner = boss; Claude Code main thread = coder; Sonnet sub-agents = workers;
  plus runtime LLM tiering). It was synthesized from the working pattern, not from an
  explicit definition in the history.

## Next 3 actions

1. **Paste BACKLOG T01 into Claude Code** — the ground-truth audit resolves every
   [VERIFY-IN-REPO] tag above and gates everything else.
2. **Run T02** — adopt these four files into the repo root, corrected against T01's
   findings, and push.
3. **Human, one quiet block (~45 min):** upload `paper/latex/arxiv_submission.zip` to
   Overleaf and compile (T16), start `READ_ME_FIRST.md`, and send the
   researcher-credit application (T19 makes it copy-paste ready).

No blocking questions — nothing prevented planning. The three judgment calls I made are
flagged above (boss/coder interpretation, S15 status, Opus-class coder assumption); T01/T03
turn them into facts instead of assumptions.
