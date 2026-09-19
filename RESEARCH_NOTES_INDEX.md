# Research Notes Index — Findings F01–F72 + F80–F83

Table of contents for `RESEARCH_NOTES.md`. The recurring thesis across all of it:
**marketed sources of edge do not beat simple baselines; transaction costs dominate
high-frequency signals; naive 1/N diversification is hard to beat.**

## Core signal modules (Phase 1, daily)
- **F01** — EDGAR keyword signal nearly dead on AAPL
- **F02** — FinBERT + ML train/test idea
- **F03** — EDGAR signal validates on GE, cuts max drawdown ~28% (the one real edge)
- **F04** — news data coverage complete
- **F07** — module_01b FinBERT architecture
- **F08** — FinBERT underperforms keywords on EDGAR (addendum: table units are ratios ×, not %; 01b's FinBERT leg was inert — see F81)
- **F09** (+update) — trained transformers don't beat keywords; **freq-spike detector is the real signal**; 01c-iii Claude reasoning
- **F10** — module_02: time-series momentum (02a) beats buy&hold on SPY; mean-reversion/ADX disappoint
- **F11/F11b** — multi-source news ≈ buy&hold (AAPL, GE); more sources don't help
- **F12/F12b** — TF-IDF+LogReg best classifier (macro-F1 0.35) yet trades like keywords (leaked identity tokens)

## Intraday (Phase 2) — the transaction-cost wall
- **F13/F13b** — intraday unblocked; **transaction-cost frequency wall**
- **F16** — true intraday news: better timestamps make it worse
- **F34–F38** — ORB, VWAP-reclaim, gap, bull-flag, failed-breakout (S12): all die to costs
- **F53–F59** — cup&handle, inside/outside bar, HOD/LOD, liquidity sweep, power hour, three-bar, round-number (S13): cost-sensitivity 0bps vs 15bps

## Portfolio + agents (Phase 3)
- **F17** (+update) — Claude agent layer: built; agents add no alpha
- **F18** — instrument-routed diversification (Combo 1) beats every standalone in-sample
- **F19/F19b** — **out-of-sample (2024-26): signals generalize but a bull regime rewards buy&hold** (paper headline); bear sub-periods
- **F51/F52** — capital manager: in-sample beats 1/N, **fails out-of-sample**
- **F62–F68** — 7 pre-registered variants (diverse-assets, consensus, regime, drawdown-overlay, vol-target, min-variance, narrative-aware) in-sample
- **F69/F70** — variants OOS + White's Reality Check: **no variant beats 1/N OOS** (RC p=0.92)

## Rigor / robustness (Sessions 10–11)
- **F20** — external adversarial review (41 issues)
- **F21** — 01a frequency-vs-sentiment ablation (frequency carries the edge)
- **F22** — cost-sensitivity (rankings stable 0–20bps)
- **F23/F23b** — White's Reality Check: no config beats B&H on mean return; Combo 1 not snooping-robust
- **F24** — pre-registered credit-event universe: drawdown reduction generalizes 7/8 names
- **F25** — random-signal Monte-Carlo control: 01a timing non-random

## Alternative data (Session 12)
- **F29** Google Trends · **F30** Form-4 insider · **F31** short interest · **F33** crypto correlation — all null (real data)
- **F26/F27/F28/F32** YouTube/Reddit/StockTwits/IG-TikTok — BLOCKED (no free history), scaffolds
- **F39–F43** stat-arb: pairs, ETF-arb, sector-rotation, Johansen basket, lead-lag — null (sector rotation window-fragile)
- **F44/F45/F46** sentiment-exhaustion — BLOCKED, scaffolds
- **F47–F50** calendar, VIX-regime, cross-asset, put/call — null/negative

## Best-of-category + champion stack + live deployment (Session 14)
- **F71** — best-of-category audit (160 rows, 0 validated-edge): champion = buy-and-hold for all 9 categories; 01a/02a retained only as defensive sleeves
- **F72** — champion stack v9 OOS (pre-registered single pass): lowest drawdown (−18.3%) but does NOT beat 1/N (White's RC p=0.973); NO WIN. Live deployment on Alpaca paper validated. See `paper/supplements/session_14_findings.md`, `paper/preregistration_s14.md`.

## Qualitative social media (Session 13, forward-only)
- **F60** module_43 narrative-aware signal — Claude reads crowd thesis; scaffold (forward accumulation)
- **F61** module_44 sentiment-exhaustion v2 — cross-platform euphoria fade; scaffold

## Tiered LLM sentiment (Session 16)
- **F80** — local open-weight sentiment benchmark; bulk default = **hermes3:8b** (flipped from qwen3:8b 2026-07-12, T04 — qwen3 won the valid-JSON/Claude-agreement rule but is ~18 s/doc; hermes3 is ~0.8 s/doc; all scorers ~chance on the weak label → a throughput pick, NOT a predictive edge). Local $0 vs Claude $43.56 / 10k docs. `modules/llm/tiered.py`; supplement `paper/supplements/session_16_findings.md`.

## Code audit + ML replay (Session 17 / T25, 2026-09-17)
- **F81** — module_01b's FinBERT scores were all exactly 0.0 (only the 8-K cover page was scored); Finding 08 measured the frequency detector alone. Event-driven replay with 20× more compute (whole filing) still adds nothing: identical drawdown, no predictive sign. The model/text is the limit, not hardware. Strengthens the null. `AUDIT_2026-09-16.md`, `experiments/ml_replay/REPORT.md`.
- **F82** — pre-registered (P-E1) follow-up: FinBERT on the EX-99 **exhibit** text (real press releases, 54–57% coverage) — drawdown identical (−57.1% GE / −80.1% AAPL), ρ vs forward return ≈ 0 (p > 0.6) at both speeds; H0 retained. The EDGAR edge is filing frequency, full stop. `experiments/ml_replay/results/replay_results_exhibits.json`.
- **F83** — 01c retrained on the filing BODY (cover page removed, label timing fixed): macro-F1 0.22 → 0.31 but still zero bearish predictions; GE DD −57.1% unchanged, trades = frequency-only count. Fourth confirmation. `results/module_01c_v2.json`, `models/*_01c_v2/`.

## Infrastructure notes
- **F05** Windows console encoding (Unicode→ASCII) · **F06** multi-stock universe requirements · **F14** press releases: no free separable source · **F15** 4-source news confirms "more sources don't help"

See `paper/full_paper.md` (main manuscript), `paper/supplements/` (per-session), `paper/preregistration_s13.md`.
