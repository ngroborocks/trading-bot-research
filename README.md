# Trading Bot Research

A modular, single-engine backtesting framework that compares trading strategies
**fairly** — every strategy runs through one identical `BacktestEngine` (capital
$100k, 0.1% commission, 0.05% slippage, strict no-look-ahead, a 2024+ hold-out
guard) — to answer one question honestly: *which widely-marketed sources of trading
edge actually beat simple baselines?*

**Paper-trading / simulation only. No real money, no live brokerage execution.**

## Headline result

Across EDGAR/news sentiment, FinBERT/DistilBERT/TF-IDF/LLM text models, momentum and
mean-reversion, intraday technical patterns, statistical arbitrage, alternative data
(Trends, insider, short-interest, crypto), an LLM agent layer, and a unified
capital-manager (plus 7 pre-registered portfolio variants):

> **The marketed edges do not beat simple baselines.** The one durable edge is
> *drawdown reduction* from an EDGAR filing-frequency detector (not sentiment).
> High-frequency intraday signals die to a transaction-cost wall. Naive **1/N
> diversification is hard to beat** — no capital-manager variant beats it
> out-of-sample (White's Reality Check p≈0.92).

The contribution is the breadth and rigor of the negative result: adversarial review,
multiple-comparison correction, pre-registration, and out-of-sample hold-out testing.

## Layout
- `modules/` — engine, loaders, strategies, portfolio/agents (see `modules/README.md`)
- `results/*.json` — per-module/-experiment backtest outputs
- `RESEARCH_NOTES.md` + `RESEARCH_NOTES_INDEX.md` — findings ledger (F01–F70)
- `paper/` — `full_paper.md` (manuscript), `latex/` (arXiv build), `supplements/` (per-session), `preregistration_s13.md`
- `run_*.py` / `fetch_*.py` / `build_*.py` — experiment drivers
- `HANDOFF.md` — current state + open blockers

## Setup
```
python -m venv venv && venv/Scripts/pip install -r requirements.txt   # pandas, numpy, yfinance, statsmodels, anthropic, ...
# .env: ANTHROPIC_API_KEY, ALPACA_KEY/ALPACA_SECRET (LLM agents + intraday). Social collectors need their own keys.
venv/Scripts/python run_capital_manager.py        # example: portfolio vs baselines
```

## Ground rules (`CLAUDE.md`)
Fair single engine · no look-ahead (`.shift(1)`, `data[:i+1]`) · 2024+ hold-out untouched
except explicit OOS · pre-registration before OOS · multiple-comparison correction on any
"winner" · survivorship bias documented loudly · forward-collected data distinguished from
backtests · no fabricated results.
