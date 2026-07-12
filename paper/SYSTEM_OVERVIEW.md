# System Overview — Modular Backtesting of Trading Signals

*A 10-minute visual walkthrough of the whole project for a reader who has not opened the paper.
Everything here traces to `RESEARCH_NOTES.md` / `results/*.json`; no new claims, no renumbered
findings. Full detail: `paper/full_paper.md`.*

---

## 1. Thesis (the honest null)

Across **15 executed autonomous sessions** (numbered 1–16; Session 15 was closed as out-of-scope)
and **~80 findings** (F01–F72 + F80; F73–F79 were reserved for the closed Session 15), one
platform tested the things marketed as trading edge — ML/LLM sentiment, multi-source news,
high-frequency intraday signals, autonomous LLM agents, "optimized" allocation — against simple
baselines, through **one identical, frozen backtest engine** with pre-registration, a single
out-of-sample pass on an untouched 2024+ hold-out, and White's Reality Check. **The result is a
null: nothing robustly beats buy-and-hold out-of-sample after multiple-comparison correction.**
The durable, honest wins are not money-printers but risk reducers — an EDGAR filing-*frequency*
detector cuts GE's drawdown from −85.5% to −57.1%, and **naive 1/N equal-weighting beats every
engineered allocator OOS**. The value is the breadth and rigor of the negative result, and it is
now running live on an Alpaca **paper** account as a capital-preservation forward test. This
document does not soften or inflate that; the null *is* the contribution (DECISIONS.md D8).

---

## 2. System flowchart

```mermaid
graph TD
    A[Data sources<br/>yfinance OHLCV 1962-2026 · EDGAR 8-K · GDELT/NYT/Benzinga news · 1-min intraday] --> B[Parquet caches<br/>data/*.parquet · data/news/ · data/intraday/]
    B --> C[Signal modules<br/>modules/strategies/** 01a-44]
    C --> D[".shift(1)<br/>no look-ahead — signal on bar t uses only t-1"]
    D --> E[Frozen BacktestEngine<br/>$100k · 0.1% commission · 0.05% slippage · rejects data from 2024+]
    E --> F[Best-of-category audit<br/>full_strategy_audit.json to champions.json]
    F --> G[Champion selection<br/>champion stack v9 · capital_manager_champions.py]
    G --> H[1/N equal-weight allocation<br/>portfolio_engine.py — the production allocator]
    H --> I[Live daily runner<br/>modules/live/daily_runner.py --book champion]
    I --> J[alpaca_executor.py<br/>marketable-limit orders]
    J --> K[Alpaca PAPER account<br/>never real money]
    I --> L[notifier.py + logs/live/daily_*.json]
    E -.reproducible numbers.-> M[results/*.json<br/>+ RESEARCH_NOTES.md findings]
```

**Two things this diagram encodes.** (1) Every strategy — from a keyword counter to an LLM agent —
enters the *same* frozen engine, which is the only reason the comparison is fair. (2) The engine
physically refuses 2024+ data (`ValueError`), so the hold-out cannot be touched during
development.

---

## 3. Module inventory

Grouped by family (the repo has ~50 strategy files under `modules/strategies/`; representative
findings shown). **Verdict key:** PRODUCTION = kept as a live/defensive component ·
RULED OUT = tested, no edge vs baseline · BENCHMARK = reference yardstick · INFRA = plumbing ·
BLOCKED = scaffold, no free historical data (raises, never fabricates).

| Component | One-line purpose | Key finding | Verdict |
|---|---|---|---|
| `long_term/module_01a_edgar_algo` | EDGAR 8-K keyword filing-frequency detector | F03 / F09 / F21 | **PRODUCTION** (drawdown reducer; defensive sleeve) |
| `long_term/module_01b_edgar_finbert` | FinBERT sentiment on 8-Ks | F08 | RULED OUT (underperforms keywords) |
| `long_term/module_01c_edgar_ml` | FinBERT fine-tune + DistilBERT + Claude on 8-Ks | F09 | RULED OUT (collapse at n≈136; no beat) |
| `long_term/module_02a_momentum` | 12-1 time-series momentum | F10 | **PRODUCTION** (defensive sleeve on SPY) |
| `long_term/module_02b_meanrev`, `02c_adx` | mean-reversion / ADX trend | F10 | RULED OUT |
| `long_term/module_03_multisource_news` | EDGAR+GDELT+NYT FinBERT | F11 | RULED OUT (more sources don't help) |
| `long_term/module_04_tfidf` | TF-IDF + LogReg keyword ML | F12 | RULED OUT (best classifier, trades like keywords) |
| `long_term/module_08_press_releases` | separable PR-wire signal | F14 | BLOCKED (no free historical PR archive) |
| `long_term/module_09_expanded_news` | 4-source Benzinga news | F15 | RULED OUT |
| `intraday/module_05_intraday_tech` | 1-min VWAP/RSI/MACD/EMA | F13 | RULED OUT (transaction-cost wall) |
| `intraday/module_06_intraday_news`, `07_combined` | intraday news / combined overlay | F16 | RULED OUT (better timestamps → worse; one 46-trade overlay survived) |
| `intraday/module_19-23`, `36-42` (patterns) | ORB, VWAP-reclaim, flag, gap, cup&handle, power-hour… | F34–F38 / F53–F59 | RULED OUT (all die to cost wall) |
| `altdata/module_11-13, 17` (social) | YouTube / Reddit / StockTwits / influencer | F26–F28 / F32 | BLOCKED (no free social history) |
| `altdata/module_14,15,16,18` | Google Trends / Form-4 insider / short interest / crypto | F29–F31 / F33 | RULED OUT (real data, null) |
| `statarb/module_24-28` | pairs / ETF-arb / sector-rotation / basket / lead-lag | F39–F43 | RULED OUT (sector-rotation window-fragile) |
| `sentiment/module_29-31` | crowd capitulation / influencer pump / divergence | F44–F46 | BLOCKED (scaffold) |
| `concepts/module_32-35` | calendar / vol-regime / cross-asset / put-call | F47–F50 | RULED OUT |
| `social/module_43-44` | narrative-aware / exhaustion v2 (Claude reads the crowd) | F60–F61 | BLOCKED (forward-only scaffold) |
| `agents/agents.py` (6 specialists + meta) | LLM reasoning agents vs their rule-based twins | F17 | RULED OUT (agents add no alpha) |
| `agents/capital_manager` (v1) | learned multi-sleeve allocator | F51 / F52 | RULED OUT (in-sample win, fails OOS) |
| `agents/capital_manager_variants` (7, pre-registered) | diverse-assets/consensus/regime/DD-overlay/vol-target/min-var/narrative | F62–F70 | RULED OUT (none beats 1/N OOS; RC p≈0.92) |
| `agents/capital_manager_champions` (**v9 champion stack**) | best-of-category equal-weight + DD/vol overlays | F71 / F72 | **PRODUCTION** (live; lowest OOS max DD −18.3%) |
| `portfolio_engine.py` | 1/N, risk-parity, Kelly allocators; Combo 1 | F18 / F19 | **PRODUCTION** (1/N is the allocator to beat) |
| buy-and-hold | the yardstick every category is measured against | F19 | BENCHMARK |
| `backtest_engine.py` | frozen single engine ($100k/0.1%/0.05%, hold-out guard) | — | INFRA |
| `data_loader` · `news_loader` · `intraday_loader` · `benzinga_loader` · `features_loader` · `universe_loader/builder` | Parquet-cached data plumbing | F04 / F06 | INFRA |
| `llm/` (`tiered` · `local_client` hermes3:8b · `claude_client`) | tiered bulk-sentiment router | F80 | INFRA (cost tier; sentiment at chance) |
| `live/` (`daily_runner` · `alpaca_executor` · `notifier` · `dashboard`) | live paper trading of the champion stack | F72 | **PRODUCTION** (paper only) |

*(Any component whose status a reader can't confirm from a finding is marked in the finding text,
not guessed here. Nothing in this table is UNVERIFIED.)*

---

## 4. How it moves together

**Two paths share one engine.** The **research path** is historical: cached Parquet data → a
signal module → `.shift(1)` → the frozen `BacktestEngine` → a numbered Finding in
`RESEARCH_NOTES.md` backed by a `results/*.json`. Development happened only on pre-2024 data; the
2024+ hold-out got a *single* pre-registered pass, and it is now spent. The **live path** reuses
the exact same signal code (never re-implemented) to compute today's target book and trade it on
Alpaca paper — a forward test of the capital-preservation champion stack, evaluated per
`docs/FORWARD_TEST_PROTOCOL.md` (first evaluation 2026-10-01, no early peeking).

The daily 16:05 loop:

```mermaid
sequenceDiagram
    participant T as Scheduled task (16:05 wkdays)
    participant R as daily_runner.py
    participant D as data/news loaders
    participant C as capital_manager_champions (v9)
    participant X as alpaca_executor.py
    participant A as Alpaca PAPER
    participant N as notifier + JSON log
    T->>R: launch --book champion
    R->>D: pull latest cached daily bars / EDGAR
    D-->>R: signals (02a_SPY, 01a_GE, 01a_AAPL, buyhold_SPY)
    R->>C: sleeve signals -> target weights (+DD & vol overlays)
    C-->>R: target book
    R->>A: read current positions (equity, holdings)
    R->>R: delta = target - held (idempotent toward target)
    R->>X: submit only the deltas (marketable-limit)
    X->>A: orders
    A-->>N: fills / status
    N->>N: write logs/live/daily_DATE.json + notify
```

Because the reconciliation is **idempotent toward the target** (delta = target − held every run),
a missed day or partial fill is simply trued up next run — the system never double-trades. (The
7/1–7/2 logged-off skips are a disclosed gap; the S4U fix is prepared in `RUNBOOK.md`.)

---

## 5. Tiered LLM routing (cost design, not alpha)

```mermaid
graph LR
    Q[Document to score] --> DEC{Tier?}
    DEC -- bulk / high-volume --> LOC[Local hermes3:8b<br/>Ollama on cuda:1 · $0]
    DEC -- reasoning / synthesis --> CL[Claude claude-sonnet-4-6<br/>~$44 / 10k docs]
    LOC -.cross_validate.-> CL
    GEM[Gemini Flash - cost-priced in F80 only, NEVER built, NEVER accuracy-tested]:::never -.-> DEC
    classDef never fill:#eee,stroke:#999,stroke-dasharray:5 5,color:#666;
```

The load-bearing fact (F80): **every** sentiment method — keywords, FinBERT, DistilBERT, TF-IDF,
Claude, and four local models — scores at **chance (0.46–0.51 directional accuracy)** on the weak
forward-return label. So the tiering choice is purely **cost/reliability, not predictive edge**:
route bulk scoring to the free local model (default **hermes3:8b**, flipped from qwen3:8b for
~22× throughput), reserve Claude for low-volume reasoning. A **Gemini Flash** middle tier was
**cost-priced in the F80 comparison only — it was never built (no `gemini_client.py`, no key) and
never accuracy-tested.**

---

## 6. Scoreboard (headline numbers)

All numbers from `paper/handout.md` / `RESEARCH_NOTES.md`; net of the frozen 0.1% + 0.05% costs.

| Result | Number | Finding |
|---|---|---|
| Live champion stack — lowest OOS max drawdown (but lowest return) | **−18.3% max DD** | F72 |
| EDGAR filing-frequency drawdown reduction (GE) | **−85.5% → −57.1%** | F03 / F09 / F21 |
| EDGAR in the 2008 GFC (GE) | **−82.7% → −27.4%** | full_paper §OOS |
| Equal-weight Combo 1 (momentum-SPY + EDGAR-GE) | **Calmar 0.29 IS → 1.33 OOS** | F18 / F19 |
| 1/N vs engineered allocators (OOS) | risk-parity 0.17, Kelly 0.21 — **none beat 1/N** (RC p≈0.92–0.97) | F52 / F70 |
| Intraday 1-minute technical (cost wall) | **−99.9% over 4,914 trades** | F13 |
| Every sentiment method (directional accuracy) | **0.46–0.51 (chance)** | F80 |
| Bulk sentiment cost, 10k docs | local **$0** vs Claude **~$44** | F80 |

**Bottom line:** the marketed edges didn't beat simple baselines. The quiet winners were a
document-frequency counter, index momentum, and equal-weight diversification — **drawdown
reducers, not money-printers.**

---

## 7. Where to go next

- **Full manuscript:** `paper/full_paper.md` (~14k words, 11 sections).
- **Start here if reading the paper:** `paper/READ_ME_FIRST.md` (reading order + honest framing).
- **Current repo state / run commands:** `PROJECT_STATE.md`.
- **What happens next (live forward test):** `docs/FORWARD_TEST_PROTOCOL.md`
  (go-live 2026-06-30, first evaluation 2026-10-01).
- **Findings ledger:** `RESEARCH_NOTES.md` + `RESEARCH_NOTES_INDEX.md`.
