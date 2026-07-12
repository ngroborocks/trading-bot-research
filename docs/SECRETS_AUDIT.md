# SECRETS_AUDIT.md — credential sweep (REPORT-ONLY)

**Date:** 2026-07-12. **Scope:** working tree + full git history (133 commits, all refs).
**Method:** `git log --all -G<pattern>` + `git grep` over history + working-tree `grep`, for
`sk-ant-`, `nvapi-`, `AIza…` (Google), `PK[A-Z0-9]{16,}` (Alpaca), `ghp_`/`github_pat_`
(GitHub), `hf_…` (HuggingFace), `AKIA…` (AWS), and `KEY=`/`SECRET=` assignments.
**Rule followed:** no full secret is printed here (masked prefixes only); **no git-history
rewrite was performed** — that needs explicit human approval.

## Findings

| # | Secret | Where | In history? | Real? | Severity | Action |
|---|--------|-------|-------------|-------|----------|--------|
| S1 | **NVIDIA NGC API key** `nvapi-9xpB…` | `HANDOFF.md` (env-var line + `.env` example block) | **Yes** — committed Session 6 (`7b4897a`, `2fb90fa`), present in all history | **YES — real key** | **HIGH** | **Human: revoke/rotate at ngc.nvidia.com.** Masked in working tree 2026-07-12. History still contains it until a rewrite (human decision). |
| S2 | Alpaca paper key `ALPACA_KEY=your…` / `ALPACA_SECRET=…` | `HANDOFF.md`, `CLAUDE.md` (`2748769` "progress report", others) | Yes | **No — placeholder** (`your_key_here`-style, len 15/18) | none | None. |
| S3 | `sk-ant-…` Anthropic key | `RESEARCH_NOTES.md:528` + Session 9 commits | Yes | **No — instructional text** ("put a real `sk-ant-...` key in `.env`"); no real key body follows | none | None. |
| S4 | `PK[A-Z0-9]{16,}` bulk hits (`PKRERERE…`, len 6k–195k) | `notebooks/01_simple_backtest_executed.ipynb` output cells, `data/*.parquet` | Yes | **No — false positive**: base64-embedded chart PNGs / parquet magic bytes in notebook output cells (3 base64/image cells; match context is mid-base64, e.g. `…jVCEHt5wyEgPKRERE…`), not Alpaca keys (which are ~20 chars) | none | None. No real `PK`-format Alpaca key exists in any tracked text file across history (`git grep PK[A-Z0-9]{18}` over all refs on `*.md`/`*.py` = empty). |
| S5 | Google `AIza…`, GitHub `ghp_`/`github_pat_`, HuggingFace `hf_`, AWS `AKIA…` | — | No | — | none | None found anywhere. |

## `.env` hygiene

- `.env` is present in the working tree with exactly three keys: `ANTHROPIC_API_KEY`,
  `ALPACA_KEY`, `ALPACA_SECRET` (names only read; values never opened).
- `.env` is correctly gitignored (line in `.gitignore`) and has **never** been committed
  (`git log --all -- .env` = empty).
- Alpaca keys verified **working** via a read-only paper-account call (prefix `PKTP…`,
  account ACTIVE). Whether they are the post-compromise *regenerated* pair is not
  determinable from the repo — **human to confirm** against the Alpaca dashboard.

## Recommended human actions (in priority order)

1. **Rotate/revoke the NGC key (S1)** at ngc.nvidia.com — fastest, fully closes the exposure
   regardless of history. The key is unused by current code (NGC path was never adopted).
2. **Confirm Alpaca key rotation** (dashboard) — the compromised pair flagged in chat should
   already be dead; verify the live pair is the regenerated one.
3. **Decide on history rewrite (optional).** Only S1 is a real leak and rotation neutralizes
   it, so a `git filter-repo` history rewrite is likely **not worth** the coordination cost
   (rewrites every downstream clone/hash). Recommend: rotate, skip the rewrite, keep the
   masked working-tree note. If the repo is ever made public, revisit. **Do not rewrite
   history without explicit approval.**

## What was NOT done (by instruction)

- No git-history rewrite / `filter-repo` / force-push.
- No full secret printed.
- No `.env` value read or modified.
