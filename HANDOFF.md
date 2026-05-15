# Handoff — Trading Bot Research Project

**Date:** May 15, 2026
**Repo:** https://github.com/ngroborocks/trading-bot-research
**Local path:** `C:\Users\NEILG\Documents\trading-bot-research`
**OS:** Windows 11 Home
**Environment:** Python 3.13.13 venv, VS Code

---

## Goal

Build a modular backtesting system to compare multiple trading strategies and write a research paper on which combinations perform best.

**Strategies to compare:**

Long-term modules:
- SEC EDGAR 8-K filings only (primary source)
- Price trend analysis / momentum + mean reversion
- Multiple official news sources combined (NYT, NewsAPI, SEC)
- Full web scrape with keyword extraction

Day-trading modules:
- Live news feeds only
- Technical indicators only (VWAP, RSI, moving averages)
- Mixed news sources
- Technical + news combined

On top of that:
- AI agent layer (LLM-based decisions via Claude API) vs. rigid algorithmic rules
- Capital allocation layer (equal weight, risk parity, Kelly) across all modules
- Every combination tested fairly: same capital ($100k), same commission (0.1%), same slippage (0.05%), same time period

**Final deliverable:** Research paper with Sharpe ratio, max drawdown, Calmar ratio, win rate per combination, including in-sample vs. out-of-sample comparison.

**Timeline:** 4 weeks. Currently end of Day 2.

---

## Current State of Code

### Files that exist and work

```
modules/
  backtest_engine.py    — Core engine. WORKING. Tested end-to-end via notebook.
  data_loader.py        — Daily OHLCV via yfinance. WORKING.
  features_loader.py    — Wide feature DataFrame (OHLCV + technicals + fundamentals
                          + macro + sentiment). WRITTEN, not yet tested end-to-end.
  intraday_loader.py    — 1-min bars via Alpaca. SCAFFOLDED — needs API keys.
  news_loader.py        — SEC EDGAR, GDELT, NewsAPI, NYT fetchers + cache.
                          WRITTEN, not yet run for any ticker.

notebooks/
  00_colab_setup.ipynb  — Google Colab + Drive setup. Ready to use.
  01_simple_backtest.ipynb  — Engine verification. PASSES end-to-end.
                              Buy-and-hold + MA crossover on SPY.

data/
  SPY.parquet           — SPY daily OHLCV, 1993–2023 (hold-out stripped).

CLAUDE.md               — Behavioural guidelines for Claude. Loaded automatically.
HANDOFF.md              — This file.
.env                    — Exists locally, no API keys filled in yet.
.gitignore              — Standard Python template.
```

### What does NOT exist yet

- Any actual strategy module (SEC module, momentum module, day-trading modules)
- Capital allocator
- AI agent layer
- Any test for `features_loader.py`
- Universe data download (only SPY is cached so far)
- Intraday data (Alpaca not set up)
- News cache for any ticker (no `fetch_edgar()` has been run yet)

---

## Architecture Decisions (locked in)

- **Format:** All data stored as Parquet (NOT CSV). 5x smaller than CSV.
- **Hold-out:** 2024-01-01 onwards is NEVER used during development. `BacktestEngine.run()` raises a hard error if you pass it data from 2024+.
- **Fair backtest:** Every strategy runs through the SAME `BacktestEngine` instance with the SAME `initial_capital=100_000`, `commission=0.001`, `slippage=0.0005`. Never change these between strategy runs.
- **No look-ahead:** Strategy functions receive only `data[:i+1]`. `get_news_before(ticker, cutoff)` enforces the same for news.
- **Cache dir:** Configurable via `TRADING_DATA_DIR` env var. Default = `data/` relative to project root. Set to a Google Drive path in Colab — see `notebooks/00_colab_setup.ipynb`.
- **Stack:** Python 3.13, pandas 3.0, yfinance 1.3, pyarrow 24, alpaca-py 0.43, vaderSentiment 3.3.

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
jupyter==1.1.1
jupyterlab==4.5.7
ipykernel (registered as "Python (trading-bot)" kernel)
```

---

## API Keys Needed (none set up yet)

All go in `.env` at the project root. The `.env` file exists but is empty.

| Key | Where to get it | Used by |
|---|---|---|
| `ALPACA_KEY` | alpaca.markets → Paper Trading → API Keys | `intraday_loader.py` |
| `ALPACA_SECRET` | Same | `intraday_loader.py` |
| `NEWSAPI_KEY` | newsapi.org (free account) | `news_loader.fetch_newsapi()` |
| `NYT_API_KEY` | developer.nytimes.com → create app → Article Search API | `news_loader.fetch_nyt()` |

**Note:** Load `.env` before imports with `from dotenv import load_dotenv; load_dotenv()`. `python-dotenv` is NOT yet installed.

---

## What Has Been Tried and Failed

1. **yfinance MultiIndex columns (FIXED).** yfinance 1.3.0 returns `('Close', 'SPY')` multi-level columns even for single-ticker downloads. `float(data["Close"].iloc[i])` raised `TypeError: float() argument must be a string or a real number, not 'Series'`. Fixed by adding `if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)` in `data_loader.py` after every `yf.download()` call.

2. **CSV cache corruption (FIXED).** The first SPY download (before the MultiIndex fix) saved a two-header-row CSV. Reading it back produced string indices and wrong column names. Fixed by: (a) deleting the corrupt CSV, (b) switching all storage to Parquet (which preserves dtypes and index types natively).

3. **Wrong Jupyter kernel in VS Code (FIXED).** Running the notebook in VS Code showed no output because VS Code used the system Python (no packages installed). Fixed by running `venv\Scripts\python.exe -m ipykernel install --user --name trading-bot --display-name "Python (trading-bot)"`. In VS Code: click kernel selector (top-right of notebook) → select "Python (trading-bot)".

4. **`parse_dates=True` warning (FIXED).** pandas 3.x deprecated automatic date format inference. Fixed by replacing `pd.read_csv(path, index_col=0, parse_dates=True)` with `pd.read_csv(path, index_col=0)` followed by `df.index = pd.to_datetime(df.index)`. Now moot since everything is Parquet.

5. **nbconvert output path (FIXED).** Running `jupyter nbconvert --output notebooks/foo.ipynb` while already in `notebooks/` as cwd created a `notebooks/notebooks/` nested path. Fixed by using `--output foo.ipynb` (filename only, not path) and running from the project root.

6. **True tick data — not available free (accepted limitation).** User wanted tick-by-tick data for all stocks. No free historical tick data source exists for US equities. Resolution: Alpaca 1-min bars for intraday strategies (free account, ~2020 onwards on free tier), daily OHLCV from yfinance for long-term strategies.

---

## Cloud / Storage Setup

- **Local:** `data/` folder in project root. Parquet files. Currently only `SPY.parquet` (8,382 rows, ~150KB).
- **Cloud option:** Google Drive via Google Colab. See `notebooks/00_colab_setup.ipynb`. Set `TRADING_DATA_DIR=/content/drive/MyDrive/trading-bot-data` before importing any module.
- **Student tip:** `.edu` Google accounts (university Workspace) typically have unlimited Drive storage. Use that account in Colab.
- **Full universe download:** `from modules.data_loader import download_universe; download_universe()` — fetches ~8,000–10,000 US-listed tickers from NASDAQ/NYSE/AMEX. Expect 3–6 hours, ~500MB–1GB as Parquet. Run overnight. Resumable.

---

## How to Resume

```powershell
cd C:\Users\NEILG\Documents\trading-bot-research
venv\Scripts\activate
git pull origin main
code .   # open VS Code
```

In VS Code: select kernel "Python (trading-bot)" when opening any notebook.

---

## Next Steps (in order)

### Immediate (next session)
1. **Test `features_loader.py` end-to-end.** Run `load_features("AAPL")` in a notebook cell and check every column group comes back correctly. Fundamentals and macro are untested.
2. **Install python-dotenv and load `.env`** so API keys work: `pip install python-dotenv`.
3. **Get Alpaca API keys** (free, 5 min): alpaca.markets → Paper Trading → API Keys → add to `.env`.
4. **Run `fetch_edgar("AAPL")`** to populate the news cache for at least one ticker and verify the full pipeline (fetch → cache → `get_news_before()` → strategy).

### Week 1 remaining
5. **Build `modules/strategies/module_01_edgar.py`** — long-term strategy using SEC 8-K filings as signal. Counts 8-K filings per trailing N days; elevated activity = sell signal (usually precedes bad news).
6. **Build `modules/strategies/module_02_momentum.py`** — 50/200 MA crossover (baseline). Already sketched in the notebook.
7. Verify both strategies run through the engine and produce plausible metrics.

### Week 2
8. Set up Alpaca intraday data download for a focused universe (start with 20-30 liquid names, not all 10,000).
9. Build day-trading strategy modules (technical indicators, live news feed simulation).
10. Decide stock universe for long-term strategies (SPY only vs. S&P 500 vs. custom).

### Week 3
11. Decide LLM for AI agent layer (Claude API is the current assumption).
12. Build capital allocator module (equal weight first, then risk parity, then Kelly).
13. Run all strategy combinations through the engine.

### Week 4
14. Out-of-sample evaluation (run everything on 2024+ data for the first and only time).
15. Write research paper. Metrics to report per strategy: total return, annualised return, Sharpe ratio, max drawdown, Calmar ratio, win rate, number of trades.

---

## GPU / AI Agent Note

Current hardware: RTX 4070 Ti + RTX 3060 Ti + Ryzen 9.

- For **Claude API agent layer** (planned week 3): GPU is irrelevant. Pure API calls.
- For **RL-based trading agent** (Deep Q-Network etc.): 4070 Ti is overkill. Existing setup is fine.
- If pivoting to **local LLM** to avoid API costs: RTX 5090 (32GB VRAM) is the right upgrade — lets you run 70B models quantized or fine-tune 7–13B models. RTX 5080 (16GB) is a middle ground. Decision deferred to week 3 when LLM choice is made.

---

## Open Questions (decide before week 2)

- Stock universe: SPY only? S&P 500? Custom liquid list?
- Intraday data: Alpaca free tier (IEX feed, ~2020 onwards) or paid tier (SIP, back to 2016)?
- LLM for agent layer: Claude API vs. local model?
- WSJ: no public API, scraping violates ToS — dropped. Replace with Benzinga (paid) if needed.
