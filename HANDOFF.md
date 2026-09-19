# Handoff — Trading Bot Research Project

**Last consolidated:** 2026-07-12 (docs merged + verified against repo — see `docs/VERIFICATION.md`. Sections below are a session ledger, newest first; dates inside each section are historical.)
**Repo:** https://github.com/ngroborocks/trading-bot-research
**Local path:** `C:\Users\NEILG\Documents\trading-bot-research`
**OS:** Windows 11 Home (desktop workstation)
**Environment:** Python 3.12.10 venv, VS Code
**User email:** neilgupta999@gmail.com
**GPU:** Dual GPU — RTX 5090 (cuda:0, 32GB) + RTX 4070 Ti (cuda:1, 12GB). **HARD RULE: ALL training/inference on cuda:1.** The 5090 is masked off in every training script via `CUDA_VISIBLE_DEVICES=1`. (Note: on the current torch 2.12.dev+cu128 build the 5090/sm_120 actually works, but we still never use it per the rule.)
**PyTorch:** 2.12.0.dev+cu128 (CUDA 12.8), transformers 5.12.1, datasets 5.0.0, anthropic 0.112.0, scikit-learn 1.9.0, accelerate 1.14.0

---

## Current state (verified 2026-07-12)

Every claim below was checked against disk / `schtasks` / a read-only Alpaca call on
2026-07-12 (`docs/VERIFICATION.md` has the item-by-item audit).

- **Science (settled):** Findings F01–F72 + F80 (F73–F79 never assigned). Nothing beats
  buy-and-hold OOS after White's Reality Check; every sentiment method — keywords, FinBERT,
  DistilBERT, TF-IDF, Claude, and four local models — scores at chance (0.46–0.51, F80);
  EDGAR filing-frequency is a real drawdown reducer (−57.1% GE max DD, F03/F21); 1/N beats
  all engineered allocators OOS (F70). **The 2024+ holdout is SPENT** (single pre-registered
  pass) — no strategy work may touch it again.
- **Live status:** champion stack v9 (lowest-DD book, −18.3%) live on the Alpaca **paper**
  account. `TradingBotDailyRunner` is **registered and running** (weekdays 16:05, since
  2026-06-30; last result 0). Caveat: task is interactive-logon-only with
  `StartWhenAvailable=false`, so runs are silently skipped when not logged in (7/1 and 7/2
  produced no logs). Verified 7/12: equity $101,569.69; 58 SPY held; GE/AAPL flat (EDGAR
  risk-off); one open SELL 1 SPY limit from Friday's run queues to Monday's open. The runner
  is idempotent toward target (57 SPY @ 43%) — the Jun-30 rebalance completed; no drift.
  Newest log `logs/live/daily_2026-07-10.json`: `status: ok`.
- **Paper:** `paper/full_paper.md` (~14k words). LaTeX arXiv-ready — 11 sections, 9 figures,
  citations resolve — and `paper/latex/arxiv_submission.zip` is built. **No PDF exists**
  (pdflatex not installed); compile on Overleaf per `paper/COMPILE_INSTRUCTIONS.md` (human).
  Reading aids all present: `paper/READ_ME_FIRST.md`, `executive_summary.md`, `handout.md`,
  `EXTERNAL_RESEARCHER_APPLICATION.md` (drafted, unsent), `paper/college_app_supplement/`.
- **LLM pipeline:** `modules/llm/` = `tiered.py` + `local_client.py` + `claude_client.py`.
  **There is no `gemini_client.py`** — the Gemini Flash tier is designed but was never built
  (`GOOGLE_API_KEY` absent; it was only cost-priced in F80, never accuracy-tested). Bulk default
  is now **`hermes3:8b`** (flipped from qwen3:8b in T04, 2026-07-12: ~0.8 s/doc vs qwen3's
  ~18 s/doc; ~chance on the label either way, so no edge cost). Claude reasoning path unchanged;
  see the F80 addendum in RESEARCH_NOTES.md.
- **Session 15 (prediction markets, F73–F79 reserved): never ran, now CLOSED.** No module,
  commits, supplement, or findings ever existed; human formally closed it as out-of-scope for
  v1.0 on 2026-07-12 (T23, option b) — rationale in PROJECT_STATE.md "Session 15 — CLOSED".
- **S14 W2/W3 (Reddit historical / YouTube / Gemini bulk / BigQuery GDELT): never
  executed** — the required keys were never added to `.env` (it holds only
  `ANTHROPIC_API_KEY`, `ALPACA_KEY`, `ALPACA_SECRET`). Unblock recipes: S14 section below.
- **Secrets:** an NVIDIA NGC API key was committed in Session 6 inside this file and remains
  in git history; masked in the working tree 2026-07-12 — **human should rotate/delete that
  NGC key**. Alpaca keys verified working (read-only); whether they are the post-compromise
  regenerated pair needs human confirmation. Full sweep: `docs/SECRETS_AUDIT.md`.

### Open items (2026-07-12)

- **Human, SECURITY — re-flagged 2026-09-17 (T25, audit C3): the leaked NGC key is STILL unrotated.**
  It remains in this repo's git history and, additionally, in plaintext in the stale Desktop
  snapshot `C:\Users\NEILG\Desktop\Trading\trading-bot-research\HANDOFF.md` and in both backup
  copies under `C:\Users\NEILG\Desktop\Trading\backup_2026-09-16\`. Revoke it at ngc.nvidia.com
  (no code uses it), then delete or scrub those copies. Coder cannot do this.
- **Human, non-coding:** Overleaf compile (T16); read the paper starting at
  `paper/READ_ME_FIRST.md`; send the researcher-credit application (T19); confirm Alpaca
  key rotation; rotate the leaked NGC key; confirm the boss/coder routing section in
  CLAUDE.md matches intent.
- **Gated (need explicit human GO):** T22 Google/S14-pipeline smoke tests; T25 Session-17
  insider/political-tracking candidate (pre-registered in
  `docs/SESSION_17_CANDIDATE_insider_tracking.md`). *(T23 Session-15 is now CLOSED, not gated.)*
- **Live system:** G5 S4U task fix prepared — needs one elevated command to apply (RUNBOOK).
- **Coder queue:** BACKLOG.md (status snapshot at top); ranked gap list in GAPS.md.

### Update 2026-09-17 (T25) — code audit, fixes, Findings 81–82 (all local commits, NOT pushed)

- **Audit:** `AUDIT_2026-09-16.md` (root) ranks every bug found in the engine, loaders, 01a/01b/01c,
  scripts and notebooks (Critical → Low). Run against the stale Desktop snapshot; its core modules
  were byte-identical to this repo, so every item applied here.
- **Finding 81 (headline):** module_01b's cached FinBERT scores were **all exactly 0.0** — only the
  first 2,048 chars (the SEC cover page) were ever scored. Finding 08 therefore measured the
  frequency-spike detector alone; its table's "357.86%" etc. were raw ratios (357.86×), corrected by
  addendum. An event-driven replay (`experiments/ml_replay/`, adversarially reviewed) giving FinBERT
  20× more compute (whole filing) changes no drawdown and has no predictive sign: model/text is the
  limit, not hardware.
- **Finding 82 (pre-registered P-E1, single pass):** fetched the EX-99 exhibits (real press releases;
  57% GE / 54% AAPL coverage) and re-ran the replay on that text — drawdown identical, ρ ≈ 0, H0
  retained. **The EDGAR edge is filing frequency, full stop.** Exhibits live only under
  `experiments/ml_replay/data_exhibits/`; the canonical `data/news/edgar` cache is unchanged.
- **Code fixes landed (one commit each, reproducing test first, `scripts/smoke_test.py` PASS
  before/after every one; tests in `tests/test_*_t25.py`, plain scripts, no pytest):**
  module_01b cache path repo-anchored + explicit pipeline device (5090 masked; stale
  `notebooks/data` cache deleted — 01b now recomputes on next run); engine `win_rate` over round
  trips (matches the paper's definition; stored `results/*.json` win_rate fields and the two cited
  0.42 values were NOT regenerated — no headline metric affected), tz-aware hold-out guard, plot
  markers at bar index; news_loader partial saves → `.partial.parquet` sidecar (never served as
  complete) + NYT 429 retries the same page; `run_ge_backtest.py` collapse window via
  `searchsorted` (headline block now prints); `create_training_data.py` was already fixed here
  (regression test only). **Left as is by decision:** module_01a/01b fixed-share sizing (audit H3)
  — changing it would invalidate every stored result; documented as a limitation in F81.
- **Doc corrections:** the B3 blocker row's claim that PR content was "captured via EDGAR EX-99.1"
  was wrong (exhibits were never fetched before F82); fixed below. MA-crossover 50/90 and 40/60
  windows tested in-sample vs 50/200 (audit §8): neither wins on Sharpe/Calmar on any ticker; no
  tuning, recorded in F81 only.
- **Not pushed:** the T25 commits sit on local `main` ahead of `origin/main` — push is a human call.

### Update 2026-09-19 (T26) — remaining audit items fixed, 01c retrained, Finding 83 (local commits, NOT pushed)

- **Every remaining audit item is now either fixed (with a reproducing test) or documented as
  deliberately left:** C1 cover-page truncation → `modules/edgar_text.filing_body` used by 01b, 01c
  and the trainer; C4 FinBERT head alignment (bearish on the negative neuron) + labels "now" =
  first close strictly after the filing; H4/M9 notebooks 01 and 03; H5 features_loader look-ahead
  (point-in-time `.info` ratios removed, quarterly statements lagged 45 days); H6 EDGAR sentiment
  from the filing body (VADER on the "8-K: accession" headline was always ~0 — and vaderSentiment
  was never installed, so the group silently returned nothing; it now warns); M2 documented, M3
  `calculate_metrics(periods_per_year=252)`, M4/M5 docstrings + progress counter, M6 memoised
  `_load_cache`. **Left by decision, documented:** fixed-share sizing (H3), keyword lists (M7),
  exhibit fetching in the canonical cache (M8), M2 equity-mark convention — all would invalidate
  stored results. Tests: `tests/test_*_t26.py` (19 tests across t25+t26, all PASS; smoke PASS).
- **Training runs (4070 Ti only; the 5090 was NOT used — the session grant was not needed):**
  01c-i FinBERT and 01c-ii DistilBERT retrained on body text into `models/*_01c_v2/` (gitignored
  weights; `metadata.json` inside). macro-F1 0.22 → 0.34 / 0.30, above the majority baseline,
  but still zero bearish predictions; backtests (`results/module_01c_v2.json`) equal the
  frequency-only run (GE −57.1% DD, 231 trades). **Finding 83.** The Claude scorer (01c-iii) was
  skipped (`run_module_01c.py --no-claude`) because it is paid — re-running it is a boss decision.
- **Data files touched:** `data/training/module_01c_labels.parquet` regenerated (+`price_date`);
  new `data/news/edgar/{GE,AAPL}_01c_{finbert,distilbert}_body.parquet`; the F09 caches and
  `results/module_01c.json` are untouched. The canonical EDGAR caches are unchanged.
- **Open (human):** push; rotate the NGC key (unchanged, see above); decide whether 01c-iii
  (Claude, ~570 paid calls) should be re-run on body text; optionally `pip install vaderSentiment`
  if the news-headline sentiment features are ever wanted (not needed by any strategy).

---

## Session 16 — Tiered LLM sentiment benchmark (DONE): Finding 80

Local open-weight **bulk** sentiment tier wired. `modules/llm/tiered.py` `DEFAULT_LOCAL_MODEL = qwen3:8b` (benchmark winner by valid-JSON → Claude-agreement 0.77; all scorers ~chance on the weak label, so this is cost/reliability, NOT edge). Free local tier ($0) for high-volume per-doc scoring + Claude as the reasoning tier — saves ~$43 / 10k docs vs Claude. `narrative_core.analyze_narrative(..., bulk_prescore=True)` consumes it. **Caveat:** qwen3 is a reasoning model (~18 s/doc) — override to `hermes3:8b` / `gemma2:9b` via `LOCAL_SENTIMENT_MODEL` if throughput matters. **(Default later flipped to `hermes3:8b` for bulk throughput — T04, 2026-07-12; see F80 addendum.)** Runs were already persisted; not re-run (qwen3 60-min run exceeds a foreground chunk; preserving the complete `results/llm_sentiment_benchmark.json`). Supplement: `paper/supplements/session_16_findings.md`.

---

## Session 14 — Best-of-category + champion stack + LIVE deployment (DONE): Findings 71–72

Audited all 160 recorded strategy rows, selected champions, built + pre-registered + OOS-tested a "champion stack" capital manager, and shipped a **live daily trader on Alpaca paper**. **Outcome: confirms the 13-session thesis — no marketed edge beats simple baselines OOS after correction; the champion stack's only OOS win is the lowest drawdown.** Supplement: `paper/supplements/session_14_findings.md`.

- **W1 (F71):** `results/full_strategy_audit.json` (160 rows; 0 validated-edge) + `paper/strategy_audit.md` + `results/champions.json`. **Champion = buy-and-hold for all 9 categories.** 01a (EDGAR) + 02a (momentum) retained only as validated *defensive* sleeves.
- **W4 (F72):** champion stack v9 = equal-weight {02a_SPY, 01a_GE, 01a_AAPL, buyhold_SPY} + 15% DD overlay + 15% vol target. Pre-registered (`paper/preregistration_s14.md`, ff747fa) BEFORE the single OOS pass. **OOS Sharpe 0.76 < 1/N 0.99 < Combo1 1.05 (NO WIN; White's RC p=0.973) but LOWEST MaxDD −18.3%** of every config. `modules/agents/capital_manager_champions.py`, `run_champion_stack.py`, `run_champion_stack_oos.py`, `results/champion_stack_{insample,oos}.json`, `results/s14_reality_check.json`.
- **W5 (live):** generalized the live system to the champion stack. `modules/live/daily_runner.py` (+`alpaca_executor.py`, `notifier.py`, `daily_runner_task.xml`). **Validated live 2026-06-29:** champion book → SELL 9 SPY (marketable limit 730.52) → Alpaca paper order `75e8330a` ACCEPTED/queued.

### Live Deployment — daily runner (Session 14, supersedes the S10 Combo-1 live_runner)

Trades the **champion stack v9** (default) or **Combo 1** on the Alpaca **paper** account. **PAPER ONLY — never real money.**

- **Run once per market day:**
  `venv\Scripts\python.exe -m modules.live.daily_runner` (champion stack; add `--book combo1` for the best-OOS-return book, `--dry-run` to compute targets without submitting, `--order-type market` to skip the marketable-limit routing).
- **Schedule (weekdays 16:05 local≈ET, after the close):**
  `schtasks /create /tn "TradingBotDailyRunner" /xml "C:\Users\NEILG\Documents\trading-bot-research\modules\live\daily_runner_task.xml"`
  (or `/sc weekly /d MON,TUE,WED,THU,FRI /st 16:05 /tr "...python.exe -m modules.live.daily_runner --book champion"`). The XML uses `IgnoreNew` (no concurrent runs) + `StartWhenAvailable=false` (a missed run is skipped, not fired late on a stale signal).
- **Crash recovery:** any failure is caught, logged to `logs/live/daily_<date>.json` with `status:"error"`, and the run aborts. Reconciliation is **idempotent toward the target** (delta = target − held each run), so a partial fill or crashed run is simply trued-up next run — **never double-trades.**
- **Pause / stop:** `schtasks /end /tn "TradingBotDailyRunner"` then `schtasks /delete /tn "TradingBotDailyRunner" /f`; flatten in the Alpaca paper dashboard.
- **Honesty caveat (F72):** champion stack had the LOWEST OOS drawdown (−18.3%) but the LOWEST OOS return/Sharpe (0.76 < Combo1 1.05). Default is capital-preservation; `--book combo1` for return. Signals are as-of the latest *cached* daily bar — refresh caches before the run for freshest signals.

### Open Blockers (Session 14) — W2 / W3 blocked on credentials (NOT in `.env`)

W2 (historical social recovery) and W3 (Google API integration) were **not executed** — the required keys were never added to `.env` (only `ANTHROPIC_API_KEY` + `ALPACA_KEY`/`SECRET` are present). No untested scaffolds were built (the repo already has many forward-only social scaffolds from S12/S13). **Unblock recipes:**

- **B14-google (W3):** add `GOOGLE_API_KEY`, `GOOGLE_CLOUD_PROJECT`, `YOUTUBE_API_KEY` to `.env`; `venv\Scripts\pip install google-cloud-aiplatform google-api-python-client praw yt-dlp pyarrow`. Then: W3.1 Gemini Flash wrapper for cheap bulk sentiment (5× cheaper than Claude Sonnet); W3.2 GDELT via the free BigQuery public dataset (refactor `news_loader` with a local-cache fallback); W3.4 YouTube Data API at scale.
- **B14-reddit (W2.1):** add `REDDIT_CLIENT_ID` + `REDDIT_CLIENT_SECRET` (create at reddit.com/prefs/apps). Pushshift is dead post-2023; use ArcticShift / Academic-Torrents archives for r/WSB/stocks/investing 2020-2023, filter ticker mentions, score via Gemini Flash, cache to `data/social/reddit_historical/{ticker}.parquet`, then backtest module_12 (→ F-next). Document the research-archive provenance/legality honestly.
- **B14-youtube (W2.2):** YouTube Data API v3 with `publishedBefore`; pull top finance videos 2020-2023 (views >100K) metadata + top comments as the "content"; score via Gemini Flash; cache to `data/social/youtube_historical/`. **Survivorship-bias caveat must be loud** (only still-popular old videos are returnable).
- **W2.4 (permanently blocked):** Twitter/snscrape (X 2023 lockdown), TikTok, Instagram — no free historical content API. Documented blocked.

---

## Goal

Build a modular backtesting system to compare multiple trading strategies and write a research paper showing which combinations perform best.

**Strategies to compare (Phase 1: Daily bars, 1993–2023):**

- `module_01a` — SEC EDGAR 8-K filings, rule-based keywords ← **VALIDATED ✓ (best EDGAR signal; GE DD −85.5%→−57.1%)**
- `module_01b` — SEC EDGAR 8-K filings, FinBERT sentiment ← **TESTED: Underperforms 01a by 4-5%**
- `module_01c` — SEC EDGAR ML, 3 submodules ← **DONE ✓ (01c-i FinBERT-FT, 01c-ii DistilBERT both collapse at n=136; 01c-iii Claude BLOCKED, B1). Finding 09**
- `module_02` — Momentum / mean-rev / ADX (02a/02b/02c) ← **DONE ✓ (02a 12-1 momentum beats B&H on SPY, Calmar 0.26). Finding 10**
- `module_03` — Multi-source news sentiment (EDGAR + GDELT + NYT, FinBERT) ← **DONE ✓ (null on AAPL; more sources didn't help; AAPL-only). Finding 11**
- `module_04` — TF-IDF + Logistic Regression keyword extraction ← **DONE ✓ (best classifier macro-F1 0.35 but trades like keywords). Finding 12**

**Phase 2: Day-trading (1-minute bars):**
- `module_05` — Intraday technicals (VWAP/RSI/MACD/EMA) ← **CODE READY, smoke-tested; backtest BLOCKED on data (B2). Finding 13**
- `module_06–07` — Intraday news + combined ← **DESIGNED, blocked on intraday data + second-level news timestamps (B2)**

**Phase 3: Portfolio + agents:**
- `portfolio_engine.py` — DONE ✓ equal/risk-parity/Kelly. **Combo 1 (02a SPY + 01a GE) equal-weight = Calmar 0.29, best in study, generalizes OOS to 1.33. Finding 18/19**
- Claude agent layer (`modules/agents/`) — BUILT, **BLOCKED** on real Anthropic key. Finding 17.

**Final deliverable:** Research paper — outline at `research_paper_outline.md`. In-sample (→2023) vs out-of-sample (2024-01..2026-05). Findings 01–19 in RESEARCH_NOTES.md; FINAL Scoreboard there; per-phase numbers in `results/*.json`.

**Timeline:** **Session 8 complete — Phases A–E done** except the two API/data blockers (Anthropic key, paid PR feed). Project is paper-ready.

---

## Session 12 — Expansion (DONE): modules 11–35 + capital manager (Findings 26–52)

Added 25 strategy families across alt-data, day-trading patterns, stat-arb, market-structure concepts, sentiment exhaustion, and a unified capital-manager agent. **Outcome: no new edge** — every honest backtest is null/negative; the capital manager does NOT beat 1/N out-of-sample (F52); social-sentiment ideas are unbacktestable for lack of free history. Full write-up: `paper/supplements/session_12_findings.md` (does NOT touch the main paper). Reality check: `results/s12_reality_check.json` (sector rotation not snooping-robust; sign-flips by window).

- **Real backtests, all null/negative:** day-trading patterns 19–23 (cost wall), stat-arb 24–28 (only sector rotation 26 mild in-sample, not robust), alt-data 14/15/16/18, concepts 32–35.
- **Capital manager** `modules/agents/capital_manager.py` (+ `run_capital_manager.py`, `run_capital_manager_oos.py`): F51 in-sample Sharpe 0.62 vs equal 0.58; **F52 OOS 0.92 < equal 0.99 < Combo 1 1.05** — overfit, does not generalize. Claude-reasoning mode built (bounded), demo not run at scale.

### Open Blockers (Session 12)
- **B12-social:** Reddit (Pushshift dead post-2023), StockTwits (paid history), YouTube/Instagram/TikTok (no free historical content API) → modules 11/12/13/17 + sentiment-exhaustion 29/30/31 are real-time-ready **scaffolds**. Unblock = collect forward into `data/news/<source>/{ticker}.parquet`.
- **B12-pcr:** real CBOE put/call history returns HTTP 403; module_35 uses a VIX proxy + a real-PCR-ready scaffold (`load_pcr_series()` reads `data/put_call_ratio.{parquet,csv}`).
- **Optional next steps:** complete the credit-event universe (energy/retail, S11 carryover); meme-name short interest (GME/AMC) for module_16's squeeze case; run the Claude capital-manager mode at scale; a formal full-config White's Reality Check including all S12 daily streams.

---

## Session 13 — Variants (pre-registered) + universe + social pipelines (DONE): Findings 53–70

Four objectives; rigorous core delivered a clean pre-registered null. Supplement: `paper/supplements/session_13_findings.md`. Index: `RESEARCH_NOTES_INDEX.md`.

- **WS4 capital-manager variants (the highlight):** `paper/preregistration_s13.md` committed BEFORE OOS (`a464a52`). 7 variants (`modules/agents/capital_manager_variants.py`) — diverse-assets/consensus/regime/drawdown-overlay/vol-target/min-variance/narrative-aware. In-sample F62–68; single OOS pass F69; **White's Reality Check F70: RC p=0.924 → NO variant beats 1/N OOS.** In-sample ranking did NOT predict OOS. `run_variants_insample.py`, `run_variants_oos.py`, `results/capital_manager_variants_*.json`, `results/s13_reality_check.json`.
- **WS2 patterns 36–42 (F53–59):** cup&handle/inside-outside/HOD-LOD/liquidity-sweep/power-hour/three-bar/round-number, each 0bps vs 15bps. All die to the cost wall; power-hour least-killed. Only AAPL/GE/SPY (+TSLA/NVDA late) have minute data.
- **WS3 social (F60–61):** `modules/live/` narrative pipeline (Claude reads the crowd) + modules 43/44. **Forward-only** — no historical social data; scaffolds raise rather than fabricate.
- **WS1 universe:** `modules/universe_loader.py` (503 names, ⚠ survivorship), `fetch_bulk_ohlcv.py` (502/503 daily OHLCV cached), `fetch_bulk_filings.py` (resumable EDGAR/Form-4, ~23 EDGAR caches so far).

### Open Blockers / deferred (Session 13)
- **B13-social-creds:** Reddit needs REDDIT_CLIENT_ID/SECRET; YouTube search needs YOUTUBE_API_KEY; StockTwits keyless = Cloudflare 403; Twitter/snscrape broken. Modules 43/44 + S12 social are forward-only until creds + ≥3–6 months accumulation.
- **B13-survivorship:** universe is *current* S&P 500 — point-in-time membership not free; universe-wide backtests are survivorship-biased (variants avoid this by using sleeves + ETFs).
- **B13-bulk-filings:** full 500-ticker EDGAR/Form-4 fetch is a multi-session resumable job (SEC ~10/s); re-run `fetch_bulk_filings.py edgar` / `form4` anytime.
- **W5.1 deferred:** moving `run_*.py`→`scripts/` breaks `from modules` imports + documented invocation; needs a sys.path-shim refactor, not done.

---

## Open Blockers

| # | Blocker | Affects | Status / Unblock |
|---|---------|---------|------------------|
| B1 | ~~`ANTHROPIC_API_KEY` placeholder~~ **RESOLVED (Session 9)** — real key added to `.env` | module_01c-iii (Claude), Phase C agents, Combo 3 | DONE. 01c-iii Claude scored (F09 update: GE Calmar 0.15 vs 01a 0.16); Phase C agents backtested (F17 update: no agent beats algo); Combo 3 (F18: negative-Sharpe). All committed Session 9. |
| B2 | ~~No intraday data~~ **RESOLVED (Session 8)** | module_05/06/07 | DONE (Finding 13b/16). |
| B3 | No free *separable historical* press-release archive (IR pages recent-only, PR wires paid, Benzinga doesn't tag PR vs news) | module_08 | **STILL OPEN.** Scaffold built (mirrors 01a). Unblock: drop `data/news/press_releases/{ticker}.parquet` from a paid PR API and run. PR content partly captured via Benzinga (09); EDGAR EX-99.1 exhibits were NOT fetched by the 01a pipeline (corrected 2026-09-17 — first fetched under F82, `experiments/ml_replay/`, where they added nothing). See Finding 14. |

---

## Live Paper Trading (Session 10, W4)

Forward-tests **Combo 1** (50% momentum on SPY via module_02a + 50% EDGAR risk-off on GE via module_01a) on the Alpaca **paper** account ($100k). Reuses the existing backtest module code to read today's LONG/FLAT exposure, sizes it to live equity, and rebalances. **Paper only — never real money.**

- **Run once per market day:** `venv\Scripts\python.exe -m modules.live.live_runner` (add `--dry-run` to compute signals without submitting orders).
- **Read the dashboard:** `venv\Scripts\python.exe -m modules.live.dashboard` (equity, P&L, positions, today's signals + reasoning; read-only).
- **Logs:** `logs/live/<YYYY-MM-DD>.json` — one per run: account snapshot, per-sleeve signals + reasoning, orders submitted. (Validated 2026-06-26: SPY 02a LONG → BUY 68 SPY queued; GE 01a FLAT/risk-off.)
- **Windows Task Scheduler (daily, after the close ~16:05 ET):**
  `schtasks /create /tn "TradingBotLive" /tr "C:\Users\NEILG\Documents\trading-bot-research\venv\Scripts\python.exe -m modules.live.live_runner" /sc weekly /d MON,TUE,WED,THU,FRI /st 16:05`
  (run from the repo dir; orders submitted while closed queue to the next open).
- **Pause / stop:** `schtasks /end /tn "TradingBotLive"` then `schtasks /delete /tn "TradingBotLive" /f`; flatten positions in the Alpaca paper dashboard or with a one-off SELL.
- **Caveat:** signals are as-of the latest *cached* daily bar (stamped `signal_date` in the log). For freshest signals, refresh caches (data_loader / news_loader.fetch_edgar) before the daily run.

---

## Runtime / Inference Mode (Session 10, W5)

"Given today, here's what to do" — advisory CLIs (do NOT trade; see `modules.live` for paper trading). Full docs: `modules/runtime/README.md`.

- `python -m modules.runtime.signal_today --ticker GE --strategy 01a` (or `--portfolio combo1`) → today's action (BUY/HOLD-long vs SELL/stay-flat) + reasoning + heuristic confidence + suggested $ size.
- `python -m modules.runtime.explain --ticker GE --strategy 01a` → `claude-sonnet-4-6` plain-English explanation of the signal.
- Strategies: `01a` (keyword EDGAR risk-off), `02a` (12-1 momentum); `combo1` = equal-weight 02a-SPY + 01a-GE.

---

## How to Resume

```powershell
cd C:\Users\NEILG\Documents\trading-bot-research
venv\Scripts\Activate.ps1
git pull origin main
code .
```

**In VS Code:** Select kernel **"Python (trading-bot)"** for notebooks. Install if missing:
```powershell
venv\Scripts\python -m ipykernel install --user --name trading-bot --display-name "Python (trading-bot)"
```

**Important:** User has student discount on NVIDIA NGC. API key configured in `$env:USERPROFILE\.ngc\config.ini` (session 6). Test NGC free tier on first job submission.

---

## Critical Constraints & Design Rules (DO NOT BREAK)

**1. Hold-out period (No-touch rule):**
- Data from 2024-01-01 onwards is RESERVED for final out-of-sample testing
- Never use 2024-2025 data during development
- `BacktestEngine` raises `ValueError` if you pass it data >= 2024-01-01

**2. Fair backtest (Engine parameters locked in):**
- All strategies: `initial_capital=100_000` (no exceptions)
- Commission: `commission=0.001` (0.1%, typical brokers)
- Slippage: `slippage=0.0005` (0.05%)
- Never change between strategy runs

**3. No look-ahead bias:**
- Strategy functions receive only `data[:i+1]` (history up to current bar)
- Signal tables pre-computed with `.shift(1)` on expanding statistics

**4. Data format (Parquet only):**
- All cached data stored as Parquet, never CSV
- Cache directory: `data/` (relative to project root)

**5. Python stack (locked in):**
- Python 3.12.10
- pandas 3.0.3, numpy 2.5.0, yfinance 1.3.0
- torch 2.12.0.dev+cu128 (CUDA 12.8, GPU), transformers 5.12.1, datasets 5.0.0, accelerate 1.14.0
- anthropic 0.112.0, scikit-learn 1.9.0
- Installed packages: requests, pyarrow, alpaca-py, vaderSentiment, python-dotenv, jupyter, jupyterlab

---

## Current State of Code (Session 6 Complete)

### What's Working ✓

| Component | Status | Last Updated | Notes |
|-----------|--------|--------------|-------|
| `backtest_engine.py` | ✓ LOCKED | Session 2 | End-to-end tested, no changes needed |
| `data_loader.py` | ✓ LOCKED | Session 4 | Fixed encoding, Parquet caching works |
| `news_loader.py` | ✓ LOCKED | Session 4 | All 3 fetchers fixed (EDGAR, GDELT, NYT) |
| `module_01a_edgar_algo.py` | ✓ VALIDATED | Session 4 | Keyword-based EDGAR signal, tested on AAPL + GE |
| `module_01b_edgar_finbert.py` | ✓ TESTED | Session 6 | FinBERT sentiment, underperforms 01a by 4-5% |
| `notebooks/03_module01a_backtest.ipynb` | ✓ COMPLETE | Session 4 | All cells pass |
| `notebooks/04_module01b_backtest.ipynb` | ✓ EXECUTED | Session 6 | All cells pass, results logged |

### What's Ready for Next Session

| Component | Status | What's Needed |
|-----------|--------|---------------|
| `train_module_01c.py` | ✓ READY | User decision: fine-tune FinBERT only? New model? Both? |
| `create_training_data.py` | ✓ READY | Creates labeled EDGAR filings (filing text + forward 30-day returns) |
| NGC cloud setup | ✓ READY | API key configured, awaiting module_01c approach decision |

### Data Cached (as of Session 6)

| Asset | Type | Rows | Date Range | Cache Path |
|-------|------|------|-----------|-----------|
| AAPL | OHLCV | 11,447 | 1980-12-12 to 2026-05-14 | `data/AAPL.parquet` |
| GE | OHLCV | 15,606 | 1962-01-02 to 2023-12-29 | `data/GE.parquet` |
| SPY | OHLCV | 8,380 | 1993-01-29 to 2026-05-14 | `data/SPY.parquet` |
| AAPL | EDGAR 8-Ks | 232 | 1996-04-12 to 2026-04-30 | `data/news/edgar/AAPL.parquet` |
| GE | EDGAR 8-Ks | 361 | 1996-10-23 to 2026-04-30 | `data/news/edgar/GE.parquet` |
| AAPL | GDELT articles | 3,249 | 2017-02-19 to 2024-01-01 | `data/news/gdelt/AAPL.parquet` |
| AAPL | NYT articles | 2,650 | 1993-01-01 to 2023-04-19 | `data/news/nyt/AAPL.parquet` |

---

## Files Actively Being Edited (Session 6)

**NEW files created:**
1. `train_module_01c.py` (290 lines) — Fine-tunes FinBERT on labeled EDGAR filings. Awaiting user decision on approach.
2. `create_training_data.py` (60 lines) — Creates training labels from EDGAR filings + forward returns.

**MODIFIED files:**
1. `modules/strategies/long_term/module_01b_edgar_finbert.py` — Added `import torch` (line 44)
2. `notebooks/04_module01b_edgar_finbert.ipynb` — Fixed Unicode characters, summary table structure. Executed successfully.
3. `RESEARCH_NOTES.md` — Added module architecture section + Finding 08 (FinBERT underperforms)
4. `HANDOFF.md` — This file (comprehensive Session 6 update)

**STABLE (not editing):**
- `modules/backtest_engine.py`
- `modules/data_loader.py`
- `modules/news_loader.py`
- `modules/strategies/long_term/module_01a_edgar_algo.py`
- All notebooks except 04

---

## What Was Done This Session (Session 6)

### 1. Tested module_01b (FinBERT) — KEY FINDING: Underperforms Keywords

**Status:** ✓ Complete

**What happened:** Fixed notebook cells and ran module_01b (FinBERT zero-shot) vs module_01a (keyword-based) on AAPL and GE.

**Results:**
```
                    AAPL 01a    AAPL 01b    GE 01a    GE 01b
total_return        357.86%     341.18%     215.41%   209.70%
sharpe_ratio        0.45        0.44        0.33      0.33
max_drawdown        -80%        -80%        -57%      -57%
calmar_ratio        0.18        0.18        0.16      0.16
```

**Key insight:** FinBERT underperforms keywords by 4-5% on both stocks. Max drawdown identical.
- **Why:** FinBERT trained on financial news, not SEC filings. Keywords target specific crisis language ("material weakness", "impairment", "going concern") that FinBERT generalizes poorly on.
- **Decision:** Skip fine-tuning FinBERT alone. Pursue custom NEW model or Claude API instead.

**Fixes made:**
- Fixed Unicode characters (changed `–` to `-` in print statements)
- Fixed summary table (constructor issue in pandas DataFrame)
- Added `import torch` to module_01b_edgar_finbert.py (line 44)
- Installed PyTorch CPU (CUDA index had issues, fell back to CPU)

### 2. Researched Cloud GPU Options

**Status:** ✓ Complete

**What was tried:**
- NGC CLI binary install (failed: ZIP corruption on download)
- NGC CLI via conda (couldn't find package)
- Google Colab (free T4 GPU, but session timeout restricts long training)
- Paperspace Gradient (works, $0.44/hr for RTX4090)
- RunPod (cheapest, $0.44/hr for RTX4090)
- AWS Educate (needs verification)

**Decision:** Use NGC cloud with student discount. Configured API key. Will test free tier on first job submission. If it charges, pivot to Colab or RunPod.

**NGC Setup Complete:**
- Created config file: `$env:USERPROFILE\.ngc\config.ini`
- Set environment variable: `NGC_API_KEY = nvapi-9xpB…[REDACTED 2026-07-12 — full key was committed here in Session 6 and remains in git history; ROTATE it — see docs/SECRETS_AUDIT.md]`
- Ready to submit training jobs via Python subprocess

### 3. Updated Documentation

**Status:** ✓ Complete

- Added "Module Architecture & Purpose" section to RESEARCH_NOTES.md (details every module 01a–07 + portfolio layer)
- Documented Finding 08: FinBERT analysis + recommendation to pursue custom ML or Claude API
- Updated HANDOFF.md with Session 6 progress
- Created train_module_01c.py (fine-tuning script, awaiting user decision on approach)

### 4. Created Training Data Pipeline

**Status:** ✓ Ready

**Files created:**
- `train_module_01c.py` — Fine-tunes FinBERT on labeled EDGAR filings (EDGAR text + forward 30-day returns)
- `create_training_data.py` — Generates training labels from historical EDGAR + price data

**Script behavior:**
- Loads EDGAR filings for AAPL (232 filings, 1996–2026)
- Loads price data (AAPL, 1980–2023)
- For each filing: computes forward return (30 days ahead)
- Labels: +1 (bullish, >5%), 0 (neutral, ±5%), -1 (bearish, <-5%)
- Outputs: CSV with filing text + label (ready for NGC)

**Ready for user decision:** Fine-tune FinBERT? Train new model? Both?

---

## What Has Been Tried and Failed (This Session + Cumulative)

### Session 6 Failures

1. **NGC CLI binary install** — ZIP download corrupted. Workaround: use NGC REST API via subprocess instead.
2. **PyTorch CUDA 12.1 install** — Index URL unreachable. Workaround: installed CPU build (slower but works).
3. **Colab for training** — Has session timeout (12-24 hours max). User wants unlimited training. Switched to NGC.
4. **Fine-tuning FinBERT as only approach** — Test showed it underperforms keywords. Decision: train new model instead.

### Cumulative (All Sessions)

| Problem | Session | Solution |
|---------|---------|----------|
| yfinance MultiIndex columns | 1-3 | Use `.columns.get_level_values(0)` |
| CSV cache corruption | 1-3 | Switched to Parquet entirely |
| Wrong Jupyter kernel | 2 | Registered venv as "Python (trading-bot)" |
| pandas 3.x `df.last()` removed | 3 | Use `df[df.index >= df.index[-1] - pd.DateOffset(years=N)]` |
| EDGAR archive JSON mismatch | 4 | Fallback: `recent = blob.get("filings", {}).get("recent") or blob` |
| GDELT API max 250 results | 4 | Quarterly chunking + deduplication |
| NYT 429 rate limit | 4 | Detect 429, sleep 60s, retry |
| Windows Unicode arrows | 4-5 | Replace `→` with `to` or `--` |
| FinBERT underperforms | 6 | Switch to custom ML or Claude API |

---

## Next Immediate Steps (post-Session 10 — paper polished, charts, live system, reviewed)

**State:** Phases A–E + Sessions 9–10 done. Session 10 added: paper polish + executive
summary + one-page handout (`paper/`), 22 charts (`charts/`, via `modules/visualization.py`),
6 category views (`results/category_views/`), a **live paper-trading system** (`modules/live/`,
validated on Alpaca) + **runtime CLI** (`modules/runtime/`), an **external adversarial review**
(F20, `paper/review_accounting.md`, 14 CRITICAL/18 IMPORTANT) with a Threats-to-Validity
addendum + fixes, a **gap audit** (`paper/plan_audit.md`), and the **01a freq-vs-sentiment
ablation** (F21: frequency alone = full −57.1% GE drawdown). Only **B3 (press releases)** blocked.

### Priority 1: Address the review's rigor critiques — ✅ DONE (Session 11, F22–F25)
- **F22 cost-sensitivity (0–20 bps):** daily rankings cost-stable; intraday is already −7.0% at 0 bps (weak signal, not a pure cost-wall).
- **F23/F23b multiple-comparison (White's Reality Check, 24 configs):** none beats B&H on mean return after correction; Combo 1's Calmar advantage is the best found but **not snooping-robust** (nominal p 0.011 → adjusted 0.32).
- **F24 pre-registered universe:** 01a drawdown reduction generalizes (7/8 names, mean +14.4 pp; GE not unique) — rebuts the selection-bias critique. (8/22 ran; energy/retail unsampled = remaining gap.)
- **F25 random-signal control:** 01a's −57.1% beats 0/1000 frequency-matched random signals — timing is non-random (event-clustered). agent_edgar 0-trade is a flat-start artifact (F17), so the daily-cadence de-confound is still open.
- Synthesized into `full_paper.md` (superlatives qualified, Section 11 robustness reframe).

### Priority 2: Finish the manuscript — ✅ LaTeX + submission package done (Session 11 W2/W3)
- `paper/latex/` is arXiv-ready (11 sections, 9 embedded figures, bibliography; static-verified — all cites/figures resolve). **pdflatex not installed locally** → compile with `paper/latex/README.md`'s command (TeX Live/MiKTeX/Overleaf) to get `main.pdf`/`main.bbl`.
- Submission: `paper/SUBMISSION_GUIDE.md` (SSRN first — arXiv needs endorsement; q-fin.TR primary), `paper/arxiv_cover_letter.md`, `paper/venue_targets.md`, `paper/college_app_supplement/`. Build zip: `python build_arxiv_zip.py`.
- Remaining open work: compile the PDF locally; complete the universe (energy/retail, 14 unfetched tickers); daily-cadence agent_edgar control; an OOS bear window.

### Priority 3: Strengthen the evidence (data; mostly future work)
- Intraday OOS (fetch 2024+ minute bars + Benzinga, re-run module_06); OOS **bear** window; GE/multi-ticker GDELT+NYT (F11b gap); paid PR feed for module_08 (B3).

### Priority 3: Paper write-up
- Expand `research_paper_outline.md` into the full manuscript using `results/*.json` + Findings.

### Known data gaps
- News (GDELT/NYT) is AAPL-only; Benzinga is 2020-2023 only.
- module_08 press releases blocked (B3, no free historical PR archive).

---

## API Keys & Secrets (all in `.env`)

> ⚠️ **As of Session 7 there is NO `.env` file in the repo and none of these keys
> are present in the environment** (verified). The statuses below are historical
> (from the laptop setup). This is the root of Open Blockers B1 (Anthropic) and
> B2 (Alpaca). Recreate `.env` with the needed keys to unblock. Never commit `.env`
> (it is gitignored).
>
> **Update 2026-07-12:** `.env` exists again with exactly `ANTHROPIC_API_KEY`,
> `ALPACA_KEY`, `ALPACA_SECRET` (B1/B2 long since resolved). NEWSAPI/NYT/NGC keys
> were never re-added. See "Current state" at the top of this file.

```
ALPACA_KEY=PK***      (Paper trading, set and tested)
ALPACA_SECRET=***     (Paper trading, set and tested)
NEWSAPI_KEY=***       (Not yet used in backtesting)
NYT_API_KEY=***       (Set and tested, works)
NGC_API_KEY=nvapi-9xpB…[REDACTED 2026-07-12 — leaked in git history; ROTATE]
```

**NGC:** Student discount applied. API key configured in `$env:USERPROFILE\.ngc\config.ini`. Ready for job submission.

---

## Architecture Summary (Locked In)

- **Backtesting:** All strategies use same engine params (initial_capital=100k, commission=0.1%, slippage=0.05%)
- **Signals:** Pre-computed daily with no look-ahead (shift(1) on expanding stats)
- **Data:** Parquet cache in `data/` directory
- **Modules:** Single-ticker per module initially (Week 1-2), portfolio engine for multi-stock (Week 3)
- **Validation:** In-sample 1993–2023, hold-out 2024–2025 for final test
- **Output:** Metrics tuple (total_return, sharpe, max_drawdown, calmar_ratio, win_rate, num_trades)

---

## Packages Installed (venv)

```
pandas==3.0.3
numpy==2.4.4
matplotlib==3.10.9
yfinance==1.3.0
requests==2.34.2
pyarrow==24.0.0
alpaca-py==0.43.4
vaderSentiment==3.3.2
python-dotenv
jupyter==1.1.1
jupyterlab==4.5.7
ipykernel (registered as "Python (trading-bot)")
torch (CPU fallback, CUDA 12.1 available)
transformers (FinBERT from HuggingFace)
```

---

## Known Gotchas

1. **FinBERT model auto-download:** First call downloads ~400MB from HuggingFace (requires internet, ~1 min). Cached locally thereafter at `~/.cache/huggingface/`.

2. **Windows path separators:** Use `Path()` from `pathlib` or raw strings (`r"..."`) for Parquet paths to avoid backslash escaping issues.

3. **GPU memory:** FinBERT in fp32 uses ~2GB VRAM. RTX 4070 Ti (12GB) has plenty. Smaller GPUs: consider quantization or CPU mode.

4. **Colab session timeouts:** 12-24 hours max. For long training, use NGC or local GPU.

5. **NGC free tier status:** Student discount confirmed, but free compute tier TBD. Will test on first job submission.

6. **EDGAR filings after 2026-05-01:** May have publish delay (SEC updates daily, not real-time). Data cached up to 2026-04-30.

---

## Quick Reference: Running Backtests

```python
from modules.backtest_engine import BacktestEngine
from modules.data_loader import load
from modules.strategies.long_term.module_01a_edgar_algo import make_strategy

# Load price data
aapl = load("AAPL")  # Returns data up to 2023-12-31 (hold-out enforced)

# Create strategy
engine = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
strategy = make_strategy("AAPL", aapl, lookback_days=30, spike_threshold=1.5)

# Run backtest
engine.run(aapl, strategy, warmup_periods=30)
metrics = engine.calculate_metrics()

# Metrics dict keys:
# total_return, annualised_return, sharpe_ratio, max_drawdown,
# calmar_ratio, win_rate, num_trades, final_equity
```

---

## Timeline & Dependencies

| Week | Milestone | Dependencies | Status |
|------|-----------|--------------|--------|
| Week 1 (complete) | Validate 01a, test 01b, decide 01c | ✓ Done | Ready for 01c training |
| Week 2 (next) | Build 01c, 02, 03; start portfolio engine | Need 01c results | Start after Session 7 |
| Week 3 | Intraday modules (05-07), AI agent layer | 01a-03 locked | Week of May 27 |
| Week 4 | Out-of-sample test (2024-2025 data) | All modules done | Final validation |

---

## Session 6 Summary

✓ module_01b tested (underperforms keywords by 4-5%)
✓ NGC cloud setup (API key configured, ready for training)
✓ training_module_01c.py created (fine-tuning script)
✓ Documentation updated (RESEARCH_NOTES + HANDOFF)
✓ Committed to GitHub (commit 7b4897a)

**Awaiting:** User decision on module_01c approach (fine-tune vs new model vs both)

**Next session:** Submit to NGC, run backtest, iterate on 01c strategy selection.
