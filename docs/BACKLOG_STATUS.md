# BACKLOG_STATUS.md — T01–T25 walked against the actual repo

**As of:** 2026-07-12 (final coder sweep). **Legend:** DONE (coder-complete, evidence given) ·
OPEN (coder-safe, being executed this sweep) · GATED (needs explicit human GO) · HUMAN
(only the human can do it) · CLOSED (decided not to do, with rationale). Rows flip OPEN→DONE
inside each packet's own commit as this sweep proceeds.

| Packet | State | Evidence |
|---|---|---|
| **T01** Ground-truth audit | DONE | `docs/VERIFICATION.md` (commit `71ba7c1`) |
| **T02** Adopt planning docs | DONE | root `CLAUDE/DECISIONS/BACKLOG/HANDOFF.md`, `docs/planner_2026-07-11/` (`8d150d1`) |
| **T03** Findings integrity + S15 | DONE | `PROJECT_STATE.md` "Known doc gaps"; Gemini re-swept clean (`d2e6259`) |
| **T04** Flip bulk sentiment model | DONE | `modules/llm/tiered.py` → `hermes3:8b`; F80 addendum (`2579fd7`) |
| **T05** Live runner + scheduled task | DONE | `schtasks` registered wkdays 16:05; HANDOFF "Current state"; S4U hardening = G5 (`cd093f5`) |
| **T06** Position reconciliation report | DONE | `scripts/reconcile_positions.py` + `logs/live/reconciliation_2026-07-12.md` (read-only; 58 SPY vs target 57 = 1-share idempotent drift) |
| **T07** Crash / double-trade drill | DONE | `scripts/crash_drill.py` + RUNBOOK "Crash / double-trade drill"; drill caught a real double-submit on restart-while-pending → smallest fix (open-order guard) in `alpaca_executor.reconcile` → both cases PASS |
| **T08** Live log policy | DONE | `.gitignore` `logs/live/*.json`; RUNBOOK policy (`0ee091d`) |
| **T09** Weekly digest + Fri task | DONE | `scripts/weekly_digest.py` + `logs/live/weekly_2026-07-12.md`; task `TradingBotWeeklyDigest` Fri 16:30 registered+queried (Next Run 7/17); notify stubbed |
| **T10** Reproducibility smoke suite | DONE | `scripts/smoke_test.py` — all 3 in-sample backtests reproduce stored results EXACTLY (|d|=0.0000), ~50s; command in `CLAUDE.md` |
| **T11** Requirements freeze | DONE | `requirements.txt` pinned/pruned + torch note; fresh venv (core subset) runs `smoke_test.py` to full PASS (PROJECT_STATE "Reproducibility") |
| **T12** Data cache manifest | DONE | `scripts/build_data_manifest.py` → `data/MANIFEST.md` (595 files / 6.7M rows / 285 MB, per-group provenance + Reddit academic-archive caveat); linked from PROJECT_STATE |
| **T13** Secrets hygiene sweep | DONE (report) | `docs/SECRETS_AUDIT.md` (`c3c0aab`); NGC-key rotation is HUMAN |
| **T14** Kill-timer-safe runner | DONE | `scripts/chunked_run.py` (`--demo` PASS: 20 items, resume, 0 rework); `run_llm_benchmark.py` local loop refactored onto it; offline test proves chunked==serial; benchmark data untouched; CLAUDE.md documented |
| **T15** Forward-test protocol | DONE | `docs/FORWARD_TEST_PROTOCOL.md` (`11d9a24`) |
| **T16** Overleaf PDF | HUMAN | needs `pdflatex`/Overleaf; `paper/COMPILE_INSTRUCTIONS.md`. No `paper/latex/main.pdf` in repo |
| **T17** Reading checklist | DONE | `paper/READING_CHECKLIST.md` — per-section verification questions, each tied to a Finding/`results/*.json`; ≤2 pages |
| **T18** External reviewer packet | DONE | `paper/review_packet/` (README index + reproduce pointer + `REVIEWER_QUESTIONS.md` — 5 specific adversarial questions on F72/F24/RC/cost-fairness/forward-test); uses `full_paper.md` (PDF pending T16) |
| **T19** Researcher application | DONE | `paper/EXTERNAL_RESEARCHER_APPLICATION.md` final-passed (F01–F72+F80, validity-audit + 1-cmd reproduce added) + `..._EMAIL.txt` plain-text; both marked READY-TO-SEND (human sends) |
| **T20** Venue deadline refresh | DONE | `paper/venue_targets.md` T20 refresh block — ICAIF (Aug 2 '26), STS 2027 (Nov 5 '26), arXiv Jan-2026 endorsement, PLOS $2,477, JRFM CHF 1,600 re-verified w/ source URLs; 6 items flagged HUMAN-VERIFY, none guessed |
| **T21** College-app supplement | DONE | `paper/college_app_supplement/` `.md` (one_pager, extended_abstract §6, research_statement) refreshed: the promised rigor tests (F22–F25/F70) were run and confirmed the null; +F80 +live deployment; honest, no overclaim. NOTE: `one_pager.tex`/`extended_abstract.tex` renders are now behind the `.md` — regenerate on next PDF build |
| **T22** Google/S14 W2/W3 verification | **CLOSED** | Human decision 2026-07-12: components were **never built** (T01: no `gemini_client.py`, no Google/Reddit/YouTube keys ever in `.env`) — nothing exists to smoke-test. Not built. |
| **T23** Session 15 close-or-finish | CLOSED | Human: S15 out-of-scope (`2c19881`); PROJECT_STATE "Session 15 — CLOSED" |
| **T24** v1.0 release tag | PENDING-HUMAN | Deps `main.pdf` (T16) — **absent from repo**, so the tag is blocked; cut after Overleaf PDF lands |
| **T25** S17 insider-tracking candidate | GATED | pre-registered `docs/SESSION_17_CANDIDATE_insider_tracking.md`; needs human GO |

## Remaining after this sweep (owner) — FINAL (sweep complete 2026-07-12)

**CODER: nothing left.** Every coder-safe packet is DONE (T01–T15 except human/gated, T17–T21),
plus the read-only diagnostic (`docs/ARCHITECTURE_AND_VALIDITY_CHECK.md`). All committed + pushed;
tree clean; `scripts/smoke_test.py` green.

**HUMAN (in rough priority order):**
1. **Rotate the leaked NGC key** (ngc.nvidia.com) + confirm Alpaca key rotation — `docs/SECRETS_AUDIT.md`. (fastest, closes the one real exposure)
2. **Apply the G5 S4U scheduled-task change** — one elevated command in `modules/live/RUNBOOK.md` (fixes logged-off skips).
3. **T16 → T24:** Overleaf-compile the paper (`paper/COMPILE_INSTRUCTIONS.md`) to produce `paper/latex/main.pdf`; **then** cut the **v1.0** tag (T24, blocked until the PDF exists).
4. **Send** the researcher-credit application when ready (`paper/EXTERNAL_RESEARCHER_APPLICATION_EMAIL.txt`, READY-TO-SEND).
5. Read the paper (`paper/READ_ME_FIRST.md` → `paper/SYSTEM_OVERVIEW.md`); get one markets-literate reviewer (`paper/review_packet/`).
6. Confirm the boss/coder routing section in `CLAUDE.md` matches intent; verify Neil's grade→STS cycle and the other `HUMAN-VERIFY` venue items (`paper/venue_targets.md`).
7. Regenerate `one_pager.tex` / `extended_abstract.tex` from the refreshed `.md` on the next PDF build (T21 note).

**GATED (needs explicit human GO):**
- **T22 — CLOSED** (components never built; not to be built).
- **T25** — S17 insider/political-tracking candidate; pre-registered, **stays gated, not started**.
