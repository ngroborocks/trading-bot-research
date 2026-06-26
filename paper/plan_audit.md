# Original-Plan Gap Audit (Session 10, W7)

Cross-reference of the original project plan (HANDOFF.md "Goal" + Session-1 module-build plan) against the delivered state (Sessions 1–10). Status: ✅ done · 🟡 partial/caveated · 🚫 blocked · ➕ added beyond plan.

## A. Planned and built

| Plan item | Status | Where |
|---|---|---|
| Locked `BacktestEngine` (100k / 0.1% / 0.05%, no look-ahead, holdout guard) | ✅ | `modules/backtest_engine.py` |
| module_01a — EDGAR keyword | ✅ validated | `modules/strategies/long_term/module_01a_edgar_algo.py`; F03 |
| module_01b — FinBERT zero-shot | ✅ tested (underperforms) | F08 (not re-run in S7+ JSONs) |
| module_01c — custom ML / LLM (i FinBERT FT, ii DistilBERT, iii Claude) | ✅ | `module_01c_edgar_ml.py`, `train_module_01c.py`; F09 + F09-update; `results/module_01c.json` |
| module_02 — momentum/mean-rev/ADX (02a/b/c) | ✅ | `module_02{a,b,c}_*.py`; F10; `results/module_02.json` |
| module_03 — multi-source news (EDGAR+GDELT+NYT) | ✅ | `module_03_multisource_news.py`; F11; `results/module_03.json` |
| module_04 — TF-IDF/LDA keyword extraction | ✅ (TF-IDF+LogReg) | `module_04_tfidf.py`; F12; `results/module_04.json` |
| module_05 — intraday technicals (VWAP/RSI/MACD/MA) | ✅ | `module_05_intraday_tech.py`; F13b; `results/module_05.json` |
| module_06 — intraday news | ✅ | `module_06_intraday_news.py`; F13b |
| module_07 — intraday combined | ✅ | `module_07_intraday_combined.py`; F13b |
| Portfolio engine + 3 allocators (equal/risk-parity/Kelly) | ✅ | `modules/portfolio_engine.py`; F18; `results/phase_d.json` |
| AI agent layer (Claude confidence/decisions) | ✅ (6 agents + meta) | `modules/agents/`; F17 + update; `results/phase_c.json` |
| In-sample vs out-of-sample (2024–2025) validation | ✅ | F19; `results/phase_e.json` |
| Research paper (Sharpe/MaxDD/Calmar/win rate) | ✅ | `paper/full_paper.md` (10 sections + addendum), `executive_summary.md`, `handout.md` |

## B. Planned and skipped / substituted (with reasoning)

- **NGC cloud training** → substituted with **local cuda:1 (4070 Ti)** once the desktop GPU was available (Session 7). Cheaper, faster, no cloud cost. Original HANDOFF NGC notes are stale.
- **module_04 as LDA** → chose **TF-IDF + Logistic Regression** (predictive directional signal vs exploratory topic model); reasoning in F12.
- **module_08 press releases (later addition to plan)** → 🚫 **blocked (B3)**: no free separable historical PR archive (IR pages recent-only, wires paid, Benzinga untagged). Scaffold built; PR content otherwise captured via EDGAR EX-99.1 (01a) + Benzinga (09). F14.
- **S&P-100 multi-ticker screener / universe** (Finding 06 aspiration) → not built as a live screener; partially addressed by the 6-ticker EDGAR expansion (F12b). Remains future work (see D).

## C. Added beyond the original plan (with reasoning)

- ➕ **module_09 (Benzinga 4-source news)** + **module_10 (timestamped intraday news)** — to test "more/better data helps" (F15/F16); both confirmed it does not.
- ➕ **Benzinga news data** (AAPL/GE/SPY via Alpaca News API) — the one obtainable timestamped historical source.
- ➕ **Bear-market sub-period analysis (F19b)** — to isolate the drawdown edge the bull OOS couldn't test.
- ➕ **GE multi-source news (F11b)** + **expanded EDGAR labels, 6 tickers (F12b)** — supplemental evidence.
- ➕ **Visualizations** (`modules/visualization.py`, 22 charts).
- ➕ **Live paper-trading system** (`modules/live/`) + **runtime CLI** (`modules/runtime/`) — forward-test + inference mode.
- ➕ **External adversarial review** (`modules/agents/accounting_reviewer.py`, F20) + Threats-to-Validity addendum.
- ➕ **Category views** (`results/category_views/`), executive summary, one-page handout.

## D. Still missing / incomplete (prioritized)

**P1 — addresses the review's strongest critiques (rigor):**
1. **Transaction-cost sensitivity analysis** — re-run headline results at 0/5/10/20 bps to test how robust "nothing beats buy-and-hold" / the cost-wall is (Review IMPORTANT). *Large; future work.*
2. **Multiple-comparison correction** — White's Reality Check / SPA on the ~10² configurations before headlining Combo 1 (Review CRITICAL). *Medium; future work.*
3. **Pre-registered credit-event universe** — to remove GE selection-on-dependent-variable bias; test EDGAR on a held-out set of distressed names (Review CRITICAL). *Large; needs data + design.*

**P2 — strengthen specific claims:**
4. **Random-signal Monte-Carlo control for the agent layer**; re-run agent_edgar at daily cadence to de-confound (Review IMPORTANT). *Medium.*
5. ~~Direct 01a frequency-only vs sentiment-only ablation~~ ✅ **DONE this session** (`run_ablation_01a.py`, F21): frequency-only reproduces the full −57.1% GE drawdown; sentiment-only reaches only −63.0%.
6. **Intraday out-of-sample** — fetch 2024+ minute bars + Benzinga, re-run module_06 overlay. *Medium.*

**P3 — data gaps:**
7. **module_08 press releases** — needs a paid PR-wire API (B3).
8. **GE/multi-ticker GDELT+NYT** — to test multi-source news on credit-event stocks beyond Benzinga (GDELT-GE fetch failed, F11b).

**Nothing P1–P3 is a correctness bug** in the delivered code/results; they are scope/rigor extensions. All are documented in HANDOFF "Next Steps" and the paper's Threats-to-Validity section.
