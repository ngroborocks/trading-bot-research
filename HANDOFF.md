# Handoff — Trading Bot Research Project

**Date:** May 15, 2026 (Session 3)
**Repo:** https://github.com/ngroborocks/trading-bot-research
**Local path:** `C:\Users\NEILG\Documents\trading-bot-research`
**OS:** Windows 11 Home
**Environment:** Python 3.13 venv, VS Code

---

## Goal

Build a modular backtesting system to compare multiple trading strategies and write a research paper on which combinations perform best.

**Strategies to compare:**

Long-term modules (daily bars):
- `module_01a` — SEC EDGAR 8-K filings, rule-based (algorithmic baseline) ← **IN PROGRESS**
- `module_01b` — SEC EDGAR 8-K filings, FinBERT sentiment (local ML) ← **NEXT**
- `module_01c` — SEC EDGAR 8-K filings, Claude API reasoning (LLM agent)
- `module_02` — Price momentum / MA crossover (50/200)
- `module_03` — Multi-source news sentiment (EDGAR + GDELT + NewsAPI)
- `module_04` — Web scrape + keyword extraction

Day-trading modules (1-minute bars):
- `module_05` — Technical indicators only (VWAP, RSI, MAs)
- `module_06` — Live news feed only
- `module_07` — Technical + news combined

Cross-cutting layers (Week 3):
- Capital allocator: equal weight → risk parity → Kelly criterion
- AI agent layer: Claude API confidence score scales position size

**Final deliverable:** Research paper comparing all module combinations on Sharpe ratio, max drawdown, Calmar ratio, win rate. In-sample (1993–2023) vs out-of-sample (2024–2025).

**Timeline:** 4 weeks. Currently end of Day 3 (Session 2).

---

## How to Resume

```powershell
cd C:\Users\NEILG\Documents\trading-bot-research
venv\Scripts\activate
git pull origin main
code .
```

In VS Code: select kernel **"Python (trading-bot)"** when opening any notebook.

---

## Complete File Inventory

```
modules/
  backtest_engine.py           WORKING. Tested end-to-end.
  data_loader.py               WORKING. yfinance daily OHLCV, Parquet cache.
  features_loader.py           WRITTEN. Not fully tested (see below).
  intraday_loader.py           WORKING. Alpaca keys set up, connection verified.
  news_loader.py               WORKING. fetch_edgar() made resilient this session.
  strategies/
    __init__.py
    long_term/
      __init__.py
      module_01a_edgar_algo.py WRITTEN this session. Ready to backtest.

notebooks/
  00_colab_setup.ipynb         Google Colab + Drive setup. Ready to use.
  01_simple_backtest.ipynb     Engine verification. PASSES end-to-end.
  02_features_test.ipynb       Features loader test. Written, not yet run.
  03_module01a_edgar_algo.ipynb Module 01a backtest. Written, not yet run end-to-end.

data/
  SPY.parquet                  SPY daily OHLCV, 1993–2023 (~435 KB).
  AAPL.parquet                 AAPL daily OHLCV, 1980–2023 (downloaded this session).
  news/edgar/AAPL.parquet      PARTIAL — 105 filings, 2015–2026 only.
                               Needs force_refresh=True to get full history (pre-2015).

.env                           API keys set up (see below).
CLAUDE.md                      Behavioural guidelines. Loaded automatically.
HANDOFF.md                     This file.
.gitignore                     Standard Python. .env is excluded.
```

---

## API Keys (all in `.env`)

```
ALPACA_KEY      = set, tested, working   (Paper Trading keys, starts with PK)
ALPACA_SECRET   = set, tested, working
NEWSAPI_KEY     = set (not yet tested)
NYT_API_KEY     = NOT SET — placeholder was wrong, needs real key from developer.nytimes.com
```

**Alpaca confirmed working** — live test pulled SPY daily bars for Jan 2023.
Paper Trading base URL: `https://paper-api.alpaca.markets` (order execution, not used directly)
Market data base URL: `https://data.alpaca.markets` (handled internally by alpaca-py SDK)

---

## Architecture (locked in)

- **Format:** All data stored as Parquet. Never CSV.
- **Hold-out:** 2024-01-01 onwards is NEVER used during development. `BacktestEngine.run()` raises hard error if you pass it 2024+ data.
- **Fair backtest:** Every strategy: `initial_capital=100_000`, `commission=0.001`, `slippage=0.0005`. Never change.
- **No look-ahead:** Strategy functions receive only `data[:i+1]`. Signal tables pre-computed with `shift(1)` on expanding stats.
- **Cache dir:** `data/` relative to project root. Configurable via `TRADING_DATA_DIR` env var.
- **Stack:** Python 3.13, pandas 3.0, yfinance 1.3, pyarrow 24, alpaca-py 0.43, vaderSentiment 3.3, python-dotenv (added this session).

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
python-dotenv          ← added this session
jupyter==1.1.1
jupyterlab==4.5.7
ipykernel (registered as "Python (trading-bot)")
```

**Not yet installed (needed for module_01b):**
- `torch` (CUDA build for RTX 4070 Ti)
- `transformers` (for FinBERT)

---

## What Was Done This Session (Session 3)

1. **Fixed keyword list in `module_01a_edgar_algo.py`.**
   Root cause: bullish keywords were press-release language ("record revenue", "beat estimates") — 8-K filings don't use those phrases. New bullish list uses SEC event language: "share repurchase program", "cash dividend", "definitive agreement", "completed the acquisition", etc. Added `html.unescape()` before matching to handle `&nbsp;` entities.

2. **Fixed position sizing in `make_strategy`.**
   Was using a fixed `position_shares=100` — meaningless when AAPL's 1993 split-adjusted price is ~$0.50 (100 shares = $50 on a $100k account). Replaced with `initial_capital` + `capital_fraction=0.95` parameters. Position is now `int(100k × 0.95 / first_bar_price)`, fully invested from bar 1.

3. **Fixed position sizing in notebook 03.**
   `buy_and_hold` and SPY benchmark both now use the same `INITIAL_CAPITAL * 0.95 / first_price` calculation. All metrics are now meaningful.

**Next step required:** Re-run `notebooks/03_module01a_edgar_algo.ipynb` top to bottom. Cell 2 should pass `force_refresh=True` to get the full pre-2015 EDGAR history (~400-800 filings).

---

## AI Model Idea (decided to discuss — for module_01b / 01c)

User proposed: train a custom model on 8-K filings up to 2016, test on 2016–2023 data.

This is different from FinBERT (which is zero-shot sentiment). The custom approach would:
- Label each 8-K filing with forward return: e.g., 5-day return after filing date (binary: up/down, or continuous)
- Vectorize text (TF-IDF, sentence embeddings, or fine-tuned BERT)
- Train classifier/regressor on pre-2016 filings
- Validate on 2016–2023 (still within in-sample; 2024+ is still the held-out test)

This slots naturally into the module plan:
- `module_01b` — FinBERT zero-shot (no training, fast baseline for ML sentiment)
- `module_01c` — Custom ML trained on labeled 8-K → return pairs (train ≤2016, validate 2016–2023), or Claude API

**Decision needed:** do we split module_01b into FinBERT + custom model, or make custom model module_01c and keep Claude API for module_01d? Discuss at start of next session.

---

## What Was Done — Session 2
2. **Set up and verified Alpaca connection.** Paper Trading keys working. Pulled live SPY bars.
3. **Discovered data.sec.gov uses Parquet not CSV** — fixed stale docstrings in `news_loader.py` and `intraday_loader.py`.
4. **Fixed `df.last("5Y")`** in `notebooks/02_features_test.ipynb` — removed in pandas 3.x. Replaced with `df[df.index >= df.index[-1] - pd.DateOffset(years=5)]`.
5. **Made `fetch_edgar()` resilient** — was crashing and losing all progress on network errors. Now wraps each archive fetch in `try/except`, prints progress per archive file, saves partial results.
6. **Built `module_01a_edgar_algo.py`** — full algorithmic EDGAR strategy:
   - Keyword scoring (`_keyword_score`) on filing full text, returns [-1, +1]
   - Filing frequency spike detection (z-score > 1.5 vs expanding baseline, shifted by 1 to avoid look-ahead)
   - Signal table pre-computed once before backtest loop — O(1) per bar during backtest
   - `make_strategy(ticker, data, ...)` returns closure ready for `BacktestEngine.run()`
7. **Built `notebooks/03_module01a_edgar_algo.ipynb`** — 6 cells: fetch EDGAR → inspect signals → backtest vs buy-and-hold → equity curve vs SPY.
8. **Built `notebooks/02_features_test.ipynb`** — tests all 5 feature groups in `features_loader.py`.

---

## What Has Been Tried and Failed

### This session:

1. **`fetch_edgar("AAPL")` DNS crash (PARTIALLY FIXED)**
   `[Errno 11001] getaddrinfo failed` for `data.sec.gov` mid-fetch.
   The first request (CIK lookup + recent filings) succeeded. The crash happened while fetching older archive files (`CIK0000320193-submissions-001.json`).
   Result: 105 filings saved (2015–2026 only). Pre-2015 filings not fetched.
   Fix applied: `try/except` around archive loop, saves partial results on crash.
   **Immediate action needed:** Run `fetch_edgar("AAPL", force_refresh=True)` to get full history.

2. **Exposed API keys in chat (mitigated)**
   User accidentally pasted Alpaca keys into chat. Old keys regenerated immediately. New keys in `.env` and confirmed working.

3. **Notebook JSON malformed (FIXED)**
   First version of `03_module01a_edgar_algo.ipynb` had literal `\n` in metadata string. Fixed by rewriting with proper JSON structure.

### From Session 1 (carried forward from previous HANDOFF):

4. **yfinance MultiIndex columns (FIXED)** — `('Close', 'SPY')` multi-level columns. Fixed with `df.columns = df.columns.get_level_values(0)`.
5. **CSV cache corruption (FIXED)** — switched all storage to Parquet.
6. **Wrong Jupyter kernel (FIXED)** — registered venv as "Python (trading-bot)" kernel.
7. **`parse_dates=True` pandas 3.x warning (FIXED)** — moot now that everything is Parquet.
8. **True tick data — not available free (accepted)** — using Alpaca 1-min bars instead.

---

## Immediate Next Steps (start of next session)

### 1. Complete the EDGAR fetch (5 min)
Open `notebooks/03_module01a_edgar_algo.ipynb`, run Cell 2:
```python
edgar_df = fetch_edgar("AAPL", force_refresh=True)
```
This will re-fetch everything. With the resilient code it will now skip any bad archive files rather than crashing. Expect ~3-5 min. You should get ~400-800 filings going back to the 1990s.

### 2. Run the full Module 01a backtest
With EDGAR cache populated, run all remaining cells in `notebooks/03_module01a_edgar_algo.ipynb`.
- Cell 3: inspect signal table — check that spike days correspond to real AAPL events
- Cell 4: signal chart — does the composite signal react to 2001 crash, 2008 crisis, COVID?
- Cell 5: backtest metrics table vs buy-and-hold
- Cell 6: equity curve with dates
- Cell 7: three-way comparison vs SPY

Share the metrics table output. The key question: does EDGAR signal reduce max drawdown vs buy-and-hold even if it doesn't beat total return?

### 3. Test `features_loader.py` (notebook 02)
Still not run end-to-end. Open `notebooks/02_features_test.ipynb`, run all cells. Fundamentals (Cell 4) will make yfinance API calls — expect ~30s. Cell 8 (fetch_edgar) can be skipped since we're doing that in step 1.

### 4. Build `module_01b_edgar_finbert.py`
Install FinBERT dependencies first:
```powershell
venv\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
venv\Scripts\pip install transformers
```
Note: `cu121` = CUDA 12.1 (matches RTX 4070 Ti drivers). Verify your CUDA version first:
```powershell
nvidia-smi
```
FinBERT model: `ProsusAI/finbert` from HuggingFace. Downloads ~440MB on first run, cached to `~/.cache/huggingface/`.

---

## Week 1 Remaining Plan

| Module | Status | ETA |
|---|---|---|
| `module_01a` — EDGAR algorithmic | Written, needs backtest run | Today |
| `module_01b` — EDGAR + FinBERT | Not started | Next session |
| `module_01c` — EDGAR + Claude API | Not started | End of week |
| `module_02` — MA crossover | Already sketched in notebook 01 | End of week |

---

## Week 2–4 Plan (unchanged from Session 1)

**Week 2:** Alpaca intraday data for 20-30 liquid names. Day-trading strategy modules (modules 05, 06, 07). Decide stock universe for long-term strategies.

**Week 3:** Capital allocator (equal weight → risk parity → Kelly). Claude API agent layer. Run all combinations.

**Week 4:** Out-of-sample evaluation on 2024+ data (first and only time). Write research paper.

---

## Module 01a Architecture (for reference)

```
modules/strategies/long_term/module_01a_edgar_algo.py

make_strategy(ticker, data, lookback_days=30, spike_threshold=1.5, position_shares=100)
  → calls _build_signal_table() once (pre-computes signals for all trading days)
  → returns strategy(history, idx) → int  (target shares, O(1) per bar)

_build_signal_table(filings, trading_index, lookback_days, spike_threshold)
  → for each trading day: count filings + average keyword score in trailing window
  → freq_signal: -1 if z-score > threshold (expanding baseline, shift(1) no look-ahead)
  → composite = kw_signal + freq_signal

_keyword_score(text) → float [-1, +1]
  → bearish keywords: restatement, fraud, SEC investigation, material weakness, etc.
  → bullish keywords: record revenue, raised guidance, FDA approval, buyback, etc.
```

**Strategy logic:**
- composite > 0.1  → long `position_shares` shares
- composite < -0.1 → flat (0 shares)
- middle           → half position

---

## BacktestEngine Interface (for writing new strategy modules)

```python
engine = BacktestEngine(initial_capital=100_000, commission=0.001, slippage=0.0005)
engine.run(data, strategy_func, warmup_periods=0)

# strategy_func signature:
def strategy(history: pd.DataFrame, idx: int) -> int:
    # history = data.iloc[:idx+1]  — NO look-ahead
    # return target position in shares (not delta, absolute target)
    # return None to hold current position

metrics = engine.calculate_metrics()
# keys: total_return, annualised_return, sharpe_ratio, max_drawdown,
#       calmar_ratio, win_rate, num_trades, final_equity
```

---

## Data Sources Summary

| Data | Source | Key | Coverage |
|---|---|---|---|
| Daily OHLCV | yfinance | None | 1993–now |
| Intraday 1-min | Alpaca IEX (free tier) | ✅ Set up | ~2016–now |
| SEC 8-K filings | SEC EDGAR | None | 1993–now |
| Global news | GDELT | None | 2015–now |
| News articles | NewsAPI | ✅ Set up | 30 days free* |
| Fundamentals | yfinance | None | ~2000–now |
| Macro (VIX, yields, DXY) | yfinance | None | varies |

*NewsAPI free tier is last 30 days only — useless for backtesting. Use EDGAR + GDELT for historical news.

---

## GPU / Hardware

RTX 4070 Ti (12GB VRAM) + RTX 3060 Ti (8GB) + Ryzen 9.

- FinBERT inference: runs on 4070 Ti, ~1s per filing. No paid plan needed.
- RL / DQN (Week 3): 4070 Ti is more than adequate.
- Local LLM inference (if chosen over Claude API): 4070 Ti runs 7B models quantized.
- NVIDIA paid plans: not needed for this project.

---

## Open Questions (decide before Week 2)

- Stock universe for long-term strategies: SPY only? S&P 500? Custom liquid list?
- Intraday data: Alpaca free IEX or paid SIP tier?
- LLM for agent layer: Claude API vs local model?
- NYT API: get a real key or drop NYT entirely (EDGAR + GDELT may be sufficient)?
