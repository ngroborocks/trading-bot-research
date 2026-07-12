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

- **Name:** `TradingBotDailyRunner` · **Schedule:** weekly MON–FRI 16:05 local · **Command:**
  `venv\Scripts\python.exe -m modules.live.daily_runner --book champion` · **Start-in:** repo
  root · **Registered:** 2026-06-30 · **Multiple-instances:** IgnoreNew ·
  **StartWhenAvailable:** false (a missed run is skipped, never fired late on a stale signal).

### Run mode — S4U fix (G5)

**Problem:** the task was registered with `LogonType = InteractiveToken` ("run only when the
user is logged on"), so it **silently skips whenever no one is logged in** — this is why
2026-07-01 and 2026-07-02 produced no log.

**Fix (approved):** switch to **S4U** — "run whether the user is logged on or not" **without a
stored password**. S4U suits this workload: the runner only makes outbound HTTPS calls (Alpaca,
yfinance) and reads local files / `.env` from the repo dir — none of which need the interactive
desktop or authenticated network shares that S4U restricts.

- The repo template `modules/live/daily_runner_task.xml` has been updated to `<LogonType>S4U`
  (source of truth for any future re-registration).
- **Applying it to the live task requires an ELEVATED (Administrator) shell** — changing an
  existing task's logon principal is an admin operation. Run **one** of these in an
  **elevated PowerShell**:

  ```powershell
  # Simplest — change only the run mode, keep schedule/command/working-dir intact:
  $p = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType S4U -RunLevel Limited
  Set-ScheduledTask -TaskName "TradingBotDailyRunner" -Principal $p
  ```
  ```cmd
  :: Alternative — re-register from the updated XML (elevated cmd/PowerShell):
  schtasks /delete /tn "TradingBotDailyRunner" /f
  schtasks /create /tn "TradingBotDailyRunner" /xml "C:\Users\NEILG\Documents\trading-bot-research\modules\live\daily_runner_task.xml" /ru "%USERNAME%"
  ```

- **Verify:** `schtasks /query /tn "TradingBotDailyRunner" /v /fo LIST` should show
  `Logon Mode: Interactive/Background` (not "Interactive only"); or in PowerShell
  `(Get-ScheduledTask -TaskName "TradingBotDailyRunner").Principal.LogonType` → `S4U`.
- **Confirmation of the runner under S4U:** the first scheduled run after the change
  (next weekday 16:05) writes `logs/live/daily_<date>.json` with `status:"ok"`; that log is the
  live proof it works under S4U. **Do not force an off-schedule run to test it** — let the
  schedule fire.

## Weekly digest (T09)

`scripts/weekly_digest.py` rolls up the last 5 daily logs (PnL, turnover, current book, equity vs
SPY drawdown over the window) into `logs/live/weekly_<date>.md` — the **reviewable artifact** the
log policy (T08) points at, so the human can watch the forward test without opening JSON. Derived
entirely from logs on disk (no data fetch, no holdout, no trading). Notifications are **stubbed**
(print only — no email/Slack). It is a run-health digest, **not** a forward-test evaluation
(`docs/FORWARD_TEST_PROTOCOL.md` gates the first real evaluation to 2026-10-01).

- Manual run: `venv\Scripts\python scripts/weekly_digest.py`
- **Scheduled task `TradingBotWeeklyDigest`** — Fridays 16:30, registered from
  `scripts/weekly_digest_task.xml` (interactive-token, per-user — **no elevation needed**; unlike
  the daily runner's S4U change in G5). Re-register if lost:
  `schtasks /create /tn "TradingBotWeeklyDigest" /xml "C:\Users\NEILG\Documents\trading-bot-research\scripts\weekly_digest_task.xml" /f`
  Verify: `schtasks /query /tn "TradingBotWeeklyDigest"`.

## Crash / double-trade drill (T07)

`scripts/crash_drill.py` adversarially tests the "never double-trades" claim with **mocked**
Alpaca clients (no real orders, no network). Two cases:

- **Case A — crash between computation and submission:** restart submits exactly the 1 needed
  order. **PASS.**
- **Case B — crash after submission, order still pending:** restart must NOT submit a duplicate.

**Finding (2026-07-12): Case B originally FAILED** — held positions don't include a
still-pending order, so a restart-while-pending recomputed the same delta and submitted a
**duplicate**. The "idempotent toward target" claim held across *days* (orders fill, held
updates) but not within the same pending window.

**Smallest fix applied (`alpaca_executor.reconcile`):** before submitting for a ticker, fetch
open orders (`GetOrdersRequest(status=OPEN)`) and **skip any ticker that already has a working
order** (marked `skipped: open order pending` in the plan). This adds one read-only GET per run;
in normal daily operation there are no leftover open orders, so behavior is unchanged. After the
fix, **both cases PASS** (`python scripts/crash_drill.py` → exit 0).

Re-run the drill any time the executor changes: `venv\Scripts\python scripts/crash_drill.py`
(exit 0 = PASS, 1 = FAIL).

## Pause / stop

- Pause: `schtasks /end /tn "TradingBotDailyRunner"`
- Remove: `schtasks /delete /tn "TradingBotDailyRunner" /f`
- Flatten positions: in the Alpaca **paper** dashboard, or a one-off dry-run-reviewed order.
