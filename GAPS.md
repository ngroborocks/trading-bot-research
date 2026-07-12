# GAPS.md — what's missing, stale, or unverified (2026-07-12)

Ranked by **how much other work each gap blocks** (not by effort). Evidence lives in
`docs/VERIFICATION.md`; task packets in `BACKLOG.md`. Owner key: HUMAN = only the human can
do it · CODER = safe for an autonomous session · GATED = needs an explicit human decision first.

## G1 — Consolidation commits are local-only (by owner order) — blocks everything downstream

This session's commits (T01 audit, T02 doc adoption, T04 flip, T13 report) exist only
locally; the owner is reviewing before any push. Until pushed, the repo on GitHub still
serves the pre-consolidation docs, the planner's next cycle would read stale state, and
T24 (v1.0 tag) is impossible.
**Owner:** HUMAN (review → say "push"). **Effort:** minutes.

## G2 — Leaked NVIDIA NGC API key in git history; Alpaca rotation unconfirmed

`nvapi-9xpB…` was committed inside HANDOFF.md in Session 6 (`7b4897a`, `2fb90fa`) and is in
every clone's history. Masked in the working tree 2026-07-12, but **history still contains
the full key**. Also: current Alpaca paper keys verified working, but whether they are the
post-compromise regenerated pair can only be confirmed in the Alpaca dashboard.
Blocks: making the repo public, external reviewer packet, v1.0 release — anything that
shares the repo. Full report: `docs/SECRETS_AUDIT.md`.
**Owner:** HUMAN — (1) revoke/rotate the NGC key at ngc.nvidia.com (fastest fix; likely
kills the problem without touching history), (2) confirm Alpaca rotation, (3) decide
whether a history rewrite is worth it (NOT recommended lightly; needs explicit approval).
**Effort:** ~10 min for (1)+(2).

## G3 — No compiled paper PDF (BACKLOG T16)

pdflatex isn't installed; `paper/latex/arxiv_submission.zip` is built and statically
verified but never compiled. Blocks the review packet (T18), venue submission, college
supplements at full quality (T21), and v1.0 attachments (T24) — the widest paper-side fanout.
**Owner:** HUMAN (~45 min: upload zip to Overleaf, compile, return PDF/log per
`paper/COMPILE_INSTRUCTIONS.md`); CODER then commits `main.pdf` or fixes LaTeX-only errors.

## G4 — Forward-test evaluation protocol not pre-registered (T15)

The live paper account is the project's only fresh OOS data and it is accruing **now**
(since 6/30). D1 requires pre-registration before any peeking; every week without a
committed protocol (evaluation date, metrics, stopping rules) erodes the claim that the
forward test is untouched OOS. Nothing else produces new evidence for the paper.
**Owner:** CODER (design-only doc; no data peeking). **Effort:** small. **Unblocked now.**
**Update 2026-07-12:** DONE — `docs/FORWARD_TEST_PROTOCOL.md` written (go-live 6/30, first eval
2026-10-01, no-early-peeking clause, metrics, 7/1–7/2 gap logged). Pre-registration only.

## G5 — Daily runner silently skips when not logged in

`TradingBotDailyRunner` is registered and healthy (last result 0), but it is
**interactive-logon-only** with `StartWhenAvailable=false`: 7/1 and 7/2 produced no runs and
no alert. Missed runs thin out the forward-test record G4 depends on; the notifier can't
fire for a run that never starts. Options: (a) accept + document (missed runs are skipped
by design, and the runner is idempotent), (b) re-register to run whether logged on or not
(needs stored credentials — security tradeoff), (c) a logon-triggered catch-up check.
Changing task behavior touches the live system → treat as gated.
**Owner:** GATED (human picks a/b/c; coder implements). **Effort:** small.
**Update 2026-07-12:** human approved option (b) S4U. Repo XML template updated to
`<LogonType>S4U`; policy + exact commands in `modules/live/RUNBOOK.md`. **Applying it to the
live task needs one ELEVATED command** (Set-ScheduledTask / re-register) — the coder session is
non-elevated, so this is the last human step to close G5. Not yet applied to the live task.

## G6 — No reproducibility smoke suite (T10) → requirements not frozen (T11)

No one-command proof that the engine still reproduces published numbers; environment grew
over 16 sessions with no `requirements.txt`. Blocks T11 and weakens T24 (a release you
can't re-run). **Owner:** CODER. **Effort:** medium. **Unblocked now.**

## G7 — Crash / double-trade drill never run (T07)

"Idempotent, never double-trades" is claimed in HANDOFF and the runner docstring but was
never adversarially tested. The live system trades (paper) money daily on that claim.
**Owner:** CODER (mock/dry-run drill; no live orders). **Effort:** small-medium.

## G8 — Live log policy undecided (T08); reconciliation not automated (T06)

7 daily logs sit untracked (`daily_2026-06-30 … 07-10`); only two older logs are tracked.
`.gitignore` has no rule for `logs/live/*.json` — they're simply never added. Positions
were manually verified today (match), but there's no `reconcile_positions.py` producing a
committed report. Blocks the weekly digest (T09) and a clean tree.
**Owner:** CODER after a one-line HUMAN choice (track vs ignore logs). **Effort:** small.

## G9 — Session 15: formally close or execute (T23)

Resolved fact: S15 **never ran** (no artifacts, no commits, no F73–F79). Since there is no
sunk work to salvage, option (b) — formal closure note in PROJECT_STATE.md — is the natural
choice per D8 (stop expanding), but the choice is explicitly the human's. Until recorded,
the findings ledger has an unexplained numbering gap for outside readers (the paper says
"~80 findings"; actual count is 73 assigned numbers).
**Owner:** GATED (human picks a/b; coder executes). **Effort:** trivial for (b).

## G10 — S14 W2/W3 Google/Reddit/YouTube pipelines: keys never added, nothing verified (T22)

Planner believed keys were added; they were not (`.env` holds only Anthropic + Alpaca).
The Gemini tier in D4 is design-only. Verification smokes may spend API quota → gated.
Blocks: nothing current — it's future-work enablement (D9 revisit).
**Owner:** GATED + HUMAN (add keys first, if wanted). **Effort:** medium.

## G11 — Data cache manifest missing (T12)

Dozens of Parquet caches have provenance only in chat history / scattered notes; the
paper's honesty framing wants it on disk. **Owner:** CODER. **Effort:** small-medium.

## G12 — Paper-adjacent quick wins not done (T17–T21)

Reading checklist (T17), reviewer packet (T18 — blocked on G3 for the PDF version),
researcher-credit application final pass + send (T19 — send is HUMAN), venue deadline
refresh (T20 — needs web verification), college supplement refresh (T21). None block
engineering work; all block the "get it read by humans" milestone.
**Owner:** CODER prep + HUMAN send/read. **Effort:** small each.

## G13 — Boss/coder routing section unconfirmed

CLAUDE.md's routing section was synthesized by the planner from the working pattern, not
from an explicit definition. One yes/no from the human closes it.
**Owner:** HUMAN. **Effort:** 1 minute.

## G14 — Kill-timer-safe chunked runner not generalized (T14); weekly digest absent (T09)

Quality-of-life for future long sessions and for watching the forward test. Nothing
currently blocked. **Owner:** CODER. **Effort:** small-medium each.

---

## Resolved this session (were gaps in the planner's HANDOFF, now closed)

- ~~Scheduled task registration unknown~~ → registered since 6/30, running, last result 0.
- ~~Live positions unknown / SELL 9 pending~~ → reconciled: 58 SPY, GE/AAPL flat, idempotent
  runner truing toward 57; account equity $101,569.69 (read-only check 7/12).
- ~~Session 15 status unknown~~ → never ran (decision still gated, G9).
- ~~Bulk model flip pending~~ → flipped to `hermes3:8b` + smoke-tested (T04 commit).
- ~~Claude Code CLI / coder model unknown~~ → CLI 2.1.207, coder = Claude Fable 5.
- ~~"Nothing credential-like in repo" unverified~~ → swept: one NGC key found (G2); no
  Anthropic/Alpaca/Google key material in tracked files or history.
