# Live Trading RUNBOOK — Alpaca PAPER account

Operational reference for the live daily runner. **PAPER ONLY — never real money.** The live
system is a forward test of the capital-preservation book (champion stack v9), not an income
attempt (DECISIONS.md D2/D7). Design + findings context: HANDOFF.md "Current state",
`paper/supplements/session_14_findings.md` (F72).

## What runs

- **Command:** `venv\Scripts\python.exe -m modules.live.daily_runner --book champion`
  (default = champion stack v9, lowest OOS max DD −18.3%; `--book combo1` = best-OOS-return
  book; `--dry-run` computes targets without submitting).
- **Schedule:** `TradingBotDailyRunner`, weekdays 16:05 local (after the close). Registered
  since 2026-06-30. See "Scheduled task" below for the run-mode policy.
- **Idempotence:** each run computes delta = target − held and trues up toward the target book;
  a partial fill or a missed day is simply corrected on the next run. Designed never to
  double-trade (adversarial drill is BACKLOG T07, not yet run).

## Live log policy (T08)

- **Format:** one JSON file per run, `logs/live/daily_<YYYY-MM-DD>.json` (account snapshot,
  per-sleeve signals + reasoning, plan target-vs-held, orders submitted, status).
- **Tracking (going forward):** daily JSON logs are **gitignored** (`logs/live/*.json`). They
  are transient run artifacts; committing one per weekday bloats history with machine output
  no one reviews line-by-line.
- **History preserved:** the two already-committed logs (`logs/live/2026-06-26.json`,
  `logs/live/daily_2026-06-29.json`) remain tracked — gitignore does not untrack them, and we
  keep them as the record of the first validated runs.
- **The reviewable artifact is the weekly digest** (`logs/live/weekly_<date>.md`, BACKLOG T09,
  not yet built): a human-readable roll-up (PnL, turnover, current book, max DD vs SPY) of the
  last 5 daily logs. Digests are Markdown and are **tracked**.
- **Retention:** keep raw daily JSON locally indefinitely (they're small and gitignored);
  never delete historical logs. If local disk ever matters, archive — don't purge.

## Scheduled task

(Populated by G5 — see the "Run mode" section added in the scheduled-task-fix commit.)

## Pause / stop

- Pause: `schtasks /end /tn "TradingBotDailyRunner"`
- Remove: `schtasks /delete /tn "TradingBotDailyRunner" /f`
- Flatten positions: in the Alpaca **paper** dashboard, or a one-off dry-run-reviewed order.
