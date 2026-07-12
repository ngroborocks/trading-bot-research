# BACKLOG.md — trading-bot-research

Dependency-ordered task packets for the Opus-class coder. Execute top-down unless a packet
lists different deps. One commit+push per packet minimum, format `"T<nn>: <what> [result]"`.
Global rules from CLAUDE.md apply to every packet (holdout untouchable, paper account only,
repo-only writes, no fabrication). Packets marked **(GATED)** need an explicit human choice
before execution. Packets marked **(HUMAN-LOOP)** contain a step only the human can do.

## Status snapshot (2026-07-12 consolidation session)

- **T01 ✅ DONE** — `docs/VERIFICATION.md` committed (12 confirmed / 4 diverged / S15 resolved).
- **T02 ✅ DONE** — four docs adopted at root, corrected per T01; originals archived in
  `docs/planner_2026-07-11/`; PROJECT_STATE.md kept. (Pushes held this session by owner order.)
- **T03 ✅ DONE** — findings integrity re-verified 2026-07-12: F01–F72 + F80 all documented,
  none fabricated/renumbered; F72→F80 gap = S15-never-ran (F73–F79 reserved, unused), explained
  once in PROJECT_STATE.md "Known doc gaps". Gemini confirmed cost-priced-only / never
  accuracy-tested across all docs + paper + LaTeX; corrected stale "default qwen3:8b" doc text
  post-flip (finding body untouched, addendum only).
- **T04 ✅ DONE** — bulk default flipped qwen3:8b → hermes3:8b; 5-doc smoke on the cuda:1
  pinned server (:11435) all valid JSON, mean 0.81 s/doc warm; F80 addendum added (notes +
  index + supplement). Claude path untouched.
- **T05 ◐ MOSTLY RESOLVED** — task was already registered (weekdays 16:05 since 6/30, last
  result 0); newest log summarized in HANDOFF "Current state". Remaining caveat:
  interactive-logon-only → missed 7/1, 7/2 (GAPS G4).
- **T06–T12, T14–T21, T24 — OPEN** (T06/T07 next by leverage; T16–T21 human-loop/paper).
- **T13 ✅ REPORT DONE** — `docs/SECRETS_AUDIT.md`: one real leak (NGC key in HANDOFF.md + git
  history, masked in working tree 2026-07-12); Alpaca/Anthropic/`sk-ant`/`PK…` hits are
  placeholders or base64 false positives. Rotation + any history rewrite are human decisions.
- **T22 ✅ CLOSED** — human decision 2026-07-12: the S14 W2/W3 components were **never built**
  (T01 proved it: no `gemini_client.py`, and no Google/Reddit/YouTube keys were ever in `.env`),
  so there is nothing to smoke-test. Not built. Rationale in PROJECT_STATE.md.
- **T23 ✅ CLOSED** — human decision 2026-07-12: Session 15 formally closed as out-of-scope
  (never ran, no sunk work). Rationale in PROJECT_STATE.md "Session 15 — CLOSED". No longer a gate.
- **T25 ⛔ GATED** — S17 insider/political-tracking candidate; pre-registered in
  `docs/SESSION_17_CANDIDATE_insider_tracking.md`; needs its own human GO.

---

### T01 — Ground-truth audit
TASK: Verify every [VERIFY-IN-REPO] item listed in HANDOFF.md against the actual repo; write `docs/VERIFICATION.md` as a table: item | expected | actual | action.
CONTEXT: The planner wrote CLAUDE/DECISIONS/BACKLOG/HANDOFF from chat history only; the repo is ground truth. Every later packet depends on this table.
DONE-WHEN: `docs/VERIFICATION.md` committed; every item marked CONFIRMED or DIVERGED with one-line evidence (path or command output).
FORBIDDEN: Fixing anything in this packet; touching 2024+ holdout; placing trades.

### T02 — Adopt the planning docs
TASK: Move CLAUDE.md, DECISIONS.md, BACKLOG.md, HANDOFF.md into repo root; correct any statement T01 marked DIVERGED (fix the doc, not the code); commit.
CONTEXT: These four files become the standing contract between planner, coder, and human. Deps: T01.
DONE-WHEN: All four at repo root, consistent with `docs/VERIFICATION.md`, pushed.
FORBIDDEN: Changing code to match docs; rewriting findings; deleting existing PROJECT_STATE.md/HANDOFF content (merge, don't clobber).

### T03 — Findings integrity + Session 15 status
TASK: Cross-check every Finding number referenced in HANDOFF.md / RESEARCH_NOTES_INDEX.md / paper supplements against RESEARCH_NOTES.md, and every referenced `results/*.json` against disk. Explicitly determine Session 15 (prediction markets, F75–F79) status: completed / partial / never ran.
CONTEXT: F75–F79 were reserved for Polymarket/Kalshi work; whether they exist is unknown. Deps: T01.
DONE-WHEN: "Known doc gaps" section in PROJECT_STATE.md updated; S15 status stated with evidence (files/commits); mismatches listed, not silently fixed.
FORBIDDEN: Fabricating or renumbering findings; creating placeholder findings.

### T04 — Flip the bulk sentiment model
TASK: In `modules/llm/tiered.py`, set `LOCAL_SENTIMENT_MODEL` / `DEFAULT_LOCAL_MODEL` from `qwen3:8b` to `hermes3:8b` (fallback `gemma2:9b` if hermes3 isn't pulled in Ollama). Smoke-test: score 5 sample docs on the cuda:1 pinned server; all valid JSON, <3s/doc.
CONTEXT: qwen3 won the selection rule but is ~15–18× too slow (~18s/doc) for bulk work; the flip was already agreed. Deps: T01.
DONE-WHEN: Constant changed, smoke output pasted into commit message, one-line addendum added to the F80 notes.
FORBIDDEN: Re-running the full benchmark; touching Claude/Gemini paths; using the 5090.

### T05 — Live runner health + scheduled task
TASK: Run `schtasks /query /tn "TradingBotDailyRunner"`; if absent, register from `modules\live\daily_runner_task.xml` (weekdays 16:05). Inspect the newest `logs/live/*.json` for a sane run (orders, positions, no errors).
CONTEXT: Registration was requested in the S14 carryover but never confirmed. Deps: T01.
DONE-WHEN: Task registered and queried successfully; newest log summarized in HANDOFF.md "Live status".
FORBIDDEN: Changing books/weights/allocations; forcing an off-schedule trading run with real orders beyond the normal daily flow.

### T06 — Position reconciliation report
TASK: Write `scripts/reconcile_positions.py`: fetch current Alpaca paper positions, compare to the champion-book targets, output `logs/live/reconciliation_<date>.md`.
CONTEXT: Around Jun 30 the account held 68 SPY with a SELL 9 queued toward 59 SPY (43%), GE/AAPL flat; whether rebalancing completed is unknown. Deps: T05.
DONE-WHEN: Report committed listing per-ticker target vs actual and any mismatch cause.
FORBIDDEN: Placing corrective orders; editing allocator or executor logic.

### T07 — Crash / double-trade drill
TASK: Simulate a daily_runner failure between order computation and submission (mock or paper), restart, and verify no double-trade occurs; document in `modules/live/RUNBOOK.md`.
CONTEXT: Crash-safety was claimed ("crash-safe, won't double-trade") but never adversarially tested. Deps: T05.
DONE-WHEN: RUNBOOK.md committed with drill steps, observed behavior, PASS/FAIL.
FORBIDDEN: Shipping executor changes unless the drill FAILS — then smallest possible fix + re-drill in the same packet.

### T08 — Live log policy
TASK: Decide tracked-vs-ignored for `logs/live/*.json`, implement via `.gitignore` or a commit policy, and add a retention note to RUNBOOK.md.
CONTEXT: Logs have been handled ad hoc (one was left uncommitted "to ignore"). Deps: T05.
DONE-WHEN: Policy written, `.gitignore`/tracking matches it, tree clean under the policy.
FORBIDDEN: Deleting historical logs.

### T09 — Weekly live digest
TASK: Add `scripts/weekly_digest.py`: summarize the last 5 live logs (PnL, turnover, current book, max DD vs SPY) into `logs/live/weekly_<date>.md`; register a weekly scheduled task (Fri 16:30).
CONTEXT: The human needs a low-effort way to watch the forward test without opening JSON. Deps: T05, T08.
DONE-WHEN: One digest generated from real logs; weekly task registered and queried.
FORBIDDEN: Email/Slack sending (stub only); modifying daily_runner.

### T10 — Reproducibility smoke suite
TASK: Create `scripts/smoke_test.py` running 3 canonical in-sample backtests (01a on GE, 02a on SPY, champion stack slice) and asserting metrics match stored `results/*.json` within tolerance; document as the standard test command in CLAUDE.md.
CONTEXT: There is currently no one-command way to prove the engine still reproduces published numbers. Deps: T01.
DONE-WHEN: Suite passes locally; command added to CLAUDE.md; committed.
FORBIDDEN: Touching 2024+ holdout; editing stored results to make assertions pass.

### T11 — Requirements freeze
TASK: Produce a pruned `requirements.txt` (actually-imported packages), plus the torch cu121 install line as a comment; verify a fresh venv can run T10's smoke suite.
CONTEXT: The env grew organically over 16 sessions (alpaca-py, anthropic, google-cloud, praw, statsmodels, etc.); nothing pins it. Deps: T10.
DONE-WHEN: Fresh-venv smoke pass documented in PROJECT_STATE.md; requirements.txt committed.
FORBIDDEN: Upgrading any pinned library version.

### T12 — Data cache manifest
TASK: Write `scripts/build_data_manifest.py` → `data/MANIFEST.md`: per parquet cache — rows, date range, size, source, license/provenance note (Reddit academic-archive caveat included).
CONTEXT: Dozens of caches exist with provenance only in chat history; the paper's honesty depends on it being on disk. Deps: T01.
DONE-WHEN: Manifest committed and linked from PROJECT_STATE.md.
FORBIDDEN: Fetching new data; deleting or "cleaning" caches.

### T13 — Secrets hygiene sweep
TASK: Scan working tree AND git history for credential patterns (`sk-ant`, `PK[A-Z0-9]{10,}`, `AIza`, 40+-char base64-ish strings near key names); confirm `.env` ignored; write `docs/SECRETS_AUDIT.md` with findings and, if any hit, human rotation steps.
CONTEXT: An Alpaca key pair was once pasted into chat and flagged for regeneration; confirm nothing similar ever landed in the repo. Deps: T01.
DONE-WHEN: Audit doc committed; each hit shown as masked prefix only.
FORBIDDEN: Printing full secrets; rewriting git history without explicit human approval.

### T14 — Kill-timer-safe job runner
TASK: Generalize the S16 chunked-run approach into `scripts/chunked_run.py` (resumable foreground chunks under ~2.5 min each with a state file); refactor `run_llm_benchmark.py` to use it; document in CLAUDE.md.
CONTEXT: The ~3-minute background-kill burned hours in S16; this makes long jobs survivable by design. Deps: T04.
DONE-WHEN: One demonstrated chunked run committed; benchmark path refactored; no behavior change to results.
FORBIDDEN: Background daemons; altering existing benchmark data.

### T15 — Forward-test evaluation protocol (design only)
TASK: Write `docs/FORWARD_TEST_PROTOCOL.md`: live paper results accrue as the *new* untouched OOS; pre-register evaluation dates (first eval ≥ 3 months after go-live), metrics (max DD vs SPY, Calmar, turnover), and stopping rules.
CONTEXT: The 2024+ holdout is spent; the live account is the only fresh OOS being generated. Pre-registration must precede any peeking (D1). Deps: T05.
DONE-WHEN: Protocol committed with an explicit first-evaluation date and "no early evaluation" clause.
FORBIDDEN: Evaluating current live results now; touching the 2024+ holdout.

### T16 — (HUMAN-LOOP) Overleaf PDF
TASK: Rebuild `paper/latex/arxiv_submission.zip` via `build_arxiv_zip.py`; hand the human exact Overleaf steps (per `paper/COMPILE_INSTRUCTIONS.md`); when they return the PDF/compile log, commit `paper/latex/main.pdf` or fix LaTeX-only errors and re-zip.
CONTEXT: pdflatex isn't installed locally; a compiled PDF is the gating artifact for review, venues, and applications. Deps: T03.
DONE-WHEN: `main.pdf` committed, OR compile blockers documented with the human's log attached.
FORBIDDEN: Altering paper content/conclusions; fabricating a PDF.

### T17 — Reading checklist for the author
TASK: Generate `paper/READING_CHECKLIST.md`: for each paper section, 2–3 verification questions tying its claims to specific Findings/results files.
CONTEXT: The author hasn't read the full manuscript end-to-end; this makes the read active instead of passive. Deps: T03.
DONE-WHEN: Checklist committed, ≤2 pages, every question answerable from repo artifacts.
FORBIDDEN: Writing a summary that substitutes for reading; editing the manuscript.

### T18 — External reviewer packet
TASK: Assemble `paper/review_packet/`: PDF (or full_paper.md if T16 pending), executive_summary.md, handout.md, a "how to reproduce" pointer, and `REVIEWER_QUESTIONS.md` (5 questions we want a markets-literate human to attack).
CONTEXT: Next milestone is one qualified human review (TAMS teacher / lab PI). Deps: T16 or T17.
DONE-WHEN: Folder committed; questions are specific (e.g., "is the F72 drawdown claim overstated?"), not generic.
FORBIDDEN: Sending anything; adding new claims.

### T19 — Researcher-credit application, ready-to-send
TASK: Final-pass `paper/EXTERNAL_RESEARCHER_APPLICATION.md` against current findings (F72, F80); produce a plain-text email-ready version alongside it.
CONTEXT: The $1k Anthropic External Researcher credits application is drafted; sending is the human's move. Deps: T03.
DONE-WHEN: Both files committed and marked READY-TO-SEND at top.
FORBIDDEN: Submitting on the human's behalf; inflating results.

### T20 — Venue deadline refresh
TASK: Update `paper/venue_targets.md`: verify current deadlines/formats for arXiv q-fin (rolling), ICAIF, NeurIPS ML4Finance-style workshops, Regeneron STS, ISEF-adjacent fairs, undergrad-friendly journals; add fit notes.
CONTEXT: Existing dates were researched months ago and may be stale. Deps: T03.
DONE-WHEN: Table updated with source URLs per date; items that can't be web-verified are marked HUMAN-VERIFY, never guessed.
FORBIDDEN: Guessing dates; submitting anywhere.

### T21 — College-app supplement refresh
TASK: Update `paper/college_app_supplement/` (one-pager, extended abstract, research statement) to final findings incl. F80 and the live deployment; keep the "independent high-school research" voice.
CONTEXT: Supplements were drafted pre-S14; they predate the champion stack and tiered-LLM results. Deps: T16 preferred, T03 minimum.
DONE-WHEN: Three docs updated, consistent with the paper's honest framing, committed.
FORBIDDEN: Overclaiming returns; touching the manuscript.

### T22 — (CLOSED 2026-07-12) Google/S14-W2/W3 pipeline verification
TASK: Verify which S14 deliverables actually exist and run: Reddit historical loader, YouTube Data API path, `gemini_client.py`, BigQuery GDELT path. One-sample smoke each; table in PROJECT_STATE.md: component | real/scaffold | smoke result.
**RESOLVED — CLOSED.** T01 proved these components were **never built**: there is no `gemini_client.py`, and no `GOOGLE_API_KEY`/`REDDIT_*`/`YOUTUBE_API_KEY` was ever added to `.env` (only Anthropic + Alpaca). There is nothing on disk to smoke-test, so the packet is closed rather than executed; **the components are NOT to be built** (out of scope, D8). Rationale in PROJECT_STATE.md "Session 15 — CLOSED" neighbourhood.
CONTEXT: Keys were added late; some recipes may never have been "lit up." Human gates this because smokes may spend API quota. Deps: T01; human GO.
DONE-WHEN: ✅ Closure recorded (no components exist to verify).
FORBIDDEN: Bulk fetches; building strategies on top; spending beyond single-sample calls; **building the never-built components.**

### T23 — (CLOSED 2026-07-12) Session 15 close-or-finish
TASK: Per T03's S15 status, human picks: (a) execute a minimum viable pre-registered Polymarket/Kalshi lead-lag test from SESSION_15_PROMPT.md, or (b) formally close S15 as out-of-scope in PROJECT_STATE.md with rationale.
**RESOLVED — option (b).** S15 never ran (no sunk work), so option (a) had no basis. Human closed S15 as out-of-scope for v1.0; rationale committed in PROJECT_STATE.md "Session 15 — CLOSED". No further action.
CONTEXT: D8 says stop expanding; option (a) exists only if partial work is already sunk. Deps: T03; human choice recorded first.
DONE-WHEN: ✅ Closure note committed in PROJECT_STATE.md.
FORBIDDEN: Starting without the recorded a/b choice; any OOS touch without pre-registration.

### T24 — v1.0 release tag
TASK: Tag `v1.0` on GitHub with release notes (headline findings, how to run live/backtests, link to paper artifacts); attach `arxiv_submission.zip` + executive summary.
CONTEXT: Freezes the citable, reviewable state of the project. Deps: T02, T10, T16.
DONE-WHEN: Tag pushed; release visible with attachments.
FORBIDDEN: Including `.env` or >100MB data files; force-push; tagging with a dirty tree.

### T25 — (GATED) Session 17 insider-tracking candidate
TASK: On explicit human GO, execute the pre-registered design in `docs/SESSION_17_CANDIDATE_insider_tracking.md` — 13F flagship-fund cloning (V1) + congressional STOCK Act purchase tracking (V2) + 50/50 blend (V3), long-only US equities, all timing on filing/disclosure date +1 (never as-of/trade date).
CONTEXT: A pre-registered candidate for a new information-edge hypothesis, distinct from all prior sessions. Rules are frozen in the doc BEFORE any data peek. Null benchmarks: SPY B&H, NANC/KRUZ ETFs, champion stack. Deps: T03 + **human GO** (shares the T23 gate).
DONE-WHEN: Human records GO; then data-plumbing + in-sample H1 packet runs with the pre-registration frozen as-is; findings or documented null committed.
FORBIDDEN: ANY execution before the gate — no 13F/congressional/market data fetch, no loader or strategy code, no backtest; touching the 2024+ holdout; placing trades; changing books/weights; altering the pre-registration after seeing data.
