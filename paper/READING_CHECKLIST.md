# READING_CHECKLIST.md — active-reading questions for the author

For each manuscript section, 2–3 questions that tie its claims to a specific Finding or
`results/*.json`. Read the section, then answer each from the cited artifact (not memory). If an
answer doesn't match the artifact, that's a doc bug to fix. ≤2 pages by design.

Manuscript: `paper/full_paper.md` (LaTeX: `paper/latex/`). Findings: `RESEARCH_NOTES.md` (+ index).
Independent validity audit backing several of these: `docs/ARCHITECTURE_AND_VALIDITY_CHECK.md`.

## Abstract & Introduction
- Does the abstract state the result as a **null** (nothing beats buy-and-hold OOS after
  correction), not a positive edge? Cross-check against `PROJECT_STATE.md` "Honest headline
  result" and D8 in `DECISIONS.md`.
- Are the three concrete wins named as **risk reducers, not return generators** (EDGAR drawdown
  −57.1%, 1/N hard to beat, intraday cost wall)? See `paper/handout.md` scoreboard.

## Methodology (the engine)
- Are the frozen engine params stated exactly `100k / 0.001 / 0.0005`? Verify against
  `modules/backtest_engine.py:14-15`.
- Does it claim no look-ahead via `.shift(1)`? Verify the signal side in
  `module_02a_momentum.py:29` (`.shift(1)`) and `module_01a_edgar_algo.py:118,126` (strict
  `published_at < date` + shifted baseline). The validity audit Q1(a) confirms one-bar lag, no
  double-shift.
- Is the 2024+ hold-out described as touched **once**, pre-registered? See
  `paper/preregistration_s14.md` (+ `backtest_engine.py:38-44` raises on holdout).

## Modules (single-name signals)
- Does the EDGAR claim attribute the edge to filing **frequency**, not sentiment? Verify F03/F09/
  F21 and `results/ablation_01a_GE.json` (freq_only ≈ full: same −57.1% GE drawdown).
- Is the intraday result reported as a **transaction-cost wall** (e.g. −99.9% / 4,914 trades)?
  Verify F13b and `results/module_05.json`. (Validity audit Q4: built + tested, not omitted.)

## Agents (LLM specialists)
- Does the paper say the 6-agent layer **adds no alpha** vs its rule-based twins? Verify F17
  (`RESEARCH_NOTES.md:516,532`) and `results/phase_c.json`.
- Is it clear the agents are **not** in the production allocation path (they were tested and
  set aside)? See validity audit Q2.

## Portfolio layer & capital allocation
- Does the paper state that the confidence-weighted meta-allocator was **built and then beaten
  OOS by naive 1/N**? Verify F51/F52 (`results/capital_manager_oos.json`) and F70 White's Reality
  Check p≈0.92 (`results/s13_reality_check.json`). This is the built-then-beaten story, not
  "never built" — validity audit Q2.
- Is Combo 1's in-sample→OOS Calmar (0.29 → 1.33) reported with the caveat that it does **not**
  survive multiple-comparison correction? Verify F18/F19/F23.

## Out-of-sample
- Is the OOS window described as a **bull regime** that rewards buy-and-hold, and the champion
  stack's only OOS win as **lowest drawdown −18.3%** (not return)? Verify F72,
  `results/champion_stack_oos.json`, `results/s14_reality_check.json` (RC p=0.973).

## Discussion / Threats to validity
- Does it disclose survivorship bias (current S&P 500 membership) and the free-tier data
  substitutions? See `data/MANIFEST.md` and D9.
- Does it acknowledge the live forward test is the only remaining fresh OOS, evaluated per a
  pre-registered protocol (first eval 2026-10-01)? See `docs/FORWARD_TEST_PROTOCOL.md`.
- Is the null framed as robust *because* of (not despite) pre-registration + White's RC +
  random-signal control? Verify F23/F25 and `docs/ARCHITECTURE_AND_VALIDITY_CHECK.md` Q1 (the
  null is a real result, not a pessimism/backtest bug).

## Conclusion
- Does the conclusion avoid any profit claim and restate paper-trading-only + honest-null as the
  contribution (D7/D8)? Cross-check `paper/executive_summary.md`.

---
*Operational footnote (not a paper claim): the live executor's "never double-trades" property was
adversarially drilled (T07) — a restart-while-pending double-submit was found and fixed
(`modules/live/RUNBOOK.md`). Relevant only to the live deployment paragraph, not the backtest
results.*
