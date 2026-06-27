# `modules/` — Architecture

Every strategy is backtested through ONE locked engine so comparisons are fair.

```
                         data_loader.load(ticker)            universe_loader (S&P500)
                                  │                          intraday_loader (1-min)
                                  ▼                          news_loader / benzinga_loader (EDGAR/news)
   strategies/*  ──make_strategy(ticker,data)──►  backtest_engine.BacktestEngine
        │                                          (capital 100k, comm 0.1%, slip 0.05%,
        │                                           warmup, no-look-ahead, holdout guard)
        │                                                     │ daily return stream
        ▼                                                     ▼
   portfolio_engine.sleeve_returns ──► allocators (equal / risk-parity / kelly)
        │                              agents/capital_manager(+_variants) (meta-allocation)
        ▼
   metrics_from_returns  →  results/*.json  →  RESEARCH_NOTES.md (Findings)
```

## Layout
- **`backtest_engine.py`** — the single locked engine (long/flat, single-ticker). All fairness flows from here.
- **`data_loader.py`** — daily OHLCV; `load(ticker, include_holdout=False)` strips 2024+ by default (hold-out guard).
- **`universe_loader.py`** — current S&P 500 membership (⚠ survivorship caveat inside).
- **`intraday_loader.py`** — Alpaca 1-min bars (`load_intraday_rth`); cached for AAPL/GE/SPY/TSLA/NVDA.
- **`news_loader.py` / `benzinga_loader.py`** — EDGAR 8-K / Form-4 / multi-source news caches.
- **`portfolio_engine.py`** — combine sleeves (return streams) via allocators; `metrics_from_returns`.
- **`strategies/`** — `long_term/` (01a-09 daily), `intraday/` (05-07,10,19-23,36-42), `statarb/` (24-28), `altdata/` (11-18), `concepts/` (32-35), `sentiment/` (29-31 scaffolds), `social/` (43-44 scaffolds).
- **`agents/`** — `agents.py`/`base_agent.py` (Claude decision agents), `capital_manager.py` (v1), `capital_manager_variants.py` (v2-v8), `accounting_reviewer.py` (adversarial reviewer).
- **`live/`** — forward social-narrative collectors (Session 13; real-time-ready, need credentials).

## Invariants (see root `CLAUDE.md`)
- One `BacktestEngine` instance config for every run — never change `initial_capital`/`commission`/`slippage` between strategies.
- Strategies see only `data[:i+1]`; signals `.shift(1)`. No look-ahead.
- 2024+ is hold-out — touched only in explicit OOS passes.
- Engine is long/flat single-ticker; long/short spreads use `portfolio_engine` return-stream models.
