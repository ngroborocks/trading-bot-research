# Session 12 Supplement — Expansion: Alt-Data, Day-Trading Patterns, Stat-Arb, Capital Manager, Sentiment Exhaustion

*Supplement to the main paper — not part of the canonical manuscript. Modules 11–35 + a unified capital-manager agent (Findings 26–52).*

## 1. What was added and why

Session 12 stress-tested the framework's core thesis — *marketed sources of edge do not beat simple baselines* — by throwing 25 new strategy families at the same single-engine, no-look-ahead backtest: eight alternative-data sources (incl. social media), five universal day-trading patterns, five statistical-arbitrage concepts, four market-structure concepts, three contrarian sentiment-exhaustion detectors, and a Claude-capable meta-allocator that manages capital across all strategies.

## 2. Data-availability triage (the honest gate)

The framework backtests on 2020–2023 and earlier. Several "alternative data" sources have **no free historical record**, so they cannot be honestly backtested — they were built as real-time-ready scaffolds with a documented blocker, **never fabricated backtests**.

| Source | Historical data 2020–23? | Outcome |
|---|---|---|
| Google Trends (14) | ✅ via pytrends (weekly, stitched) | Real backtest — null |
| SEC Form 4 insider (15) | ✅ via EDGAR submissions+XML | Real backtest — null (sparse) |
| FINRA short interest (16) | ✅ via FINRA **Query API** (CDN blocked) | Real backtest — null |
| Crypto/BTC (18) | ✅ via yfinance | Real backtest — null |
| Reddit/WSB (12) | ❌ Pushshift dead post-2023 | Scaffold + blocker |
| StockTwits (13) | ❌ history is paid | Scaffold + blocker |
| YouTube (11) | ❌ no time-faithful archive | Scaffold + blocker |
| Instagram/TikTok (17) | ❌ no free content API | Scaffold + blocker |
| Real CBOE put/call (35) | ❌ CDN returns HTTP 403 | VIX proxy used; scaffold for real PCR |

All sentiment-exhaustion modules (29/30/31) depend on the blocked social sources, so they are scaffolds too. Four social sources that vendors *claim* are accessible turned out to require paid history or are dead — documented in HANDOFF Open Blockers.

## 3. Master scoreboard (Session 12)

All backtests use the locked `BacktestEngine` (100k, 0.1% commission, 0.05% slippage) or, for long/short spreads it cannot represent, a return-stream model with the same costs on turnover. **Every result is null, negative, or blocked.**

| # | Module | Verdict | Key number |
|---|---|---|---|
| 19 | Opening-range breakout | ❌ negative | −76/−69/−94% (AAPL/GE/SPY), ~1.3–2k trades |
| 20 | VWAP reclaim/reject | ❌ negative | ≈ −99% all three (no edge even at 0 cost) |
| 21 | Bull-flag continuation | ❌ negative | −23/−23/−3%, ~coin-flip pre-cost |
| 22 | Gap-and-go / gap-fill | ❌ negative | best SPY gap-and-go +3.6% « +53% B&H |
| 23 | Failed-breakout reversal | ❌ negative | ≈ −99.9% all three, 4–5.5k trades |
| 24 | Pairs (cointegration) | ⚪ null | 1/8 cointegrated (chance), all neg Sharpe |
| 25 | ETF vs constituents | ⚪ null | not cointegrated, −56% (gross also neg) |
| 26 | **Sector rotation** | ⚠️ in-sample +, **not robust** | Calmar 0.149 vs SPY 0.131 (2000–23); **sign flips over 1998–23**; adj p = 1.0 |
| 27 | Cointegrated basket (Johansen) | ⚪ null | none cointegrated; −7 to −15% |
| 28 | Lead-lag | ⚪ null | tiny lag-1 reversal noise; −94%+ after costs |
| 14 | Google Trends | ⚪ null | no strategy beats B&H; NVDA-contrarian = 1/8 noise |
| 15 | Form-4 insider | ⚪ null | AAPL 0 clusters; GE −13.7% & Ford +0.1% « B&H |
| 16 | Short interest | ⚪ null | no variant beats B&H; contrarian harmful |
| 18 | Crypto correlation | ⚪ null | BTC lead ≈ 0.05 (noise); loses to holding NVDA |
| 32 | Calendar effects | ⚪ null | only FOMC-day sig (unadjusted); TOM « B&H |
| 33 | VIX volatility regime | ❌ negative | filter hurts risk-adj at every threshold |
| 34 | Cross-asset signals | ⚪ null | \|r\| < 0.09, cost-killed, priced-in |
| 35 | Put/call extremes | ⚪ null | real PCR blocked; VIX-proxy contrarian « B&H |
| 11/12/13/17/29/30/31 | Social + sentiment-exhaustion | 🔒 blocked | scaffolds; no free historical data |

## 4. The capital manager (W6) — the headline negative

A unified meta-allocator (`modules/agents/capital_manager.py`) allocates across the 8 daily strategies that produce usable return streams (01a/02a/04/03/09), weighting by confidence × recent-accuracy × diversity, rebalanced monthly, self-adjusting, under a concentration cap and a portfolio drawdown de-risk overlay. A Claude-reasoning mode (`mode="claude"`) produces logged chain-of-thought weight decisions. The intraday and alt-data modules are **excluded as inputs** — they are cost-killed or blocked, so they carry no usable historical signal.

| | In-sample Sharpe / Calmar | **Out-of-sample** Sharpe / Calmar / MaxDD |
|---|---|---|
| capital_manager | 0.62 / 0.32 | 0.92 / 1.06 / −21.1% |
| equal-weight (1/N) | 0.58 / 0.27 | **0.99** / 1.04 / −24.3% |
| Combo 1 (02a+01a) | 0.36 / 0.29 | **1.05 / 1.33 / −19.0%** |

In-sample the capital manager has the best Sharpe — but **out-of-sample its edge over naive 1/N vanishes** (0.92 < 0.99), and the simple two-instrument Combo 1 beats both on every metric. The confidence-weighting overfit. This is the cleanest result of the session: a Claude-capable meta-allocator **does not beat equal-weight out-of-sample** — the project's recurring DeMiguel (2009) finding, now extended to an LLM-driven manager.

## 5. Multiple-comparison check (W7)

Across Sessions 11–12 the project has searched ≈49 module-level configurations (and well over 100 internal variants — 8 pairs, 3 baskets, 60 lead-lag tests, etc.). The only in-sample positives were sector rotation (26) and the capital manager. The capital manager fails directly out-of-sample (§4). Sector rotation was bootstrapped (stationary block, 2000 resamples) on its Sharpe differential vs SPY: over the full 1998–2023 history it is **−0.054 (nominal p = 0.98)** — not even nominally significant, and the sign flips relative to the 2000–2023 sub-window, confirming window-fragility. Bonferroni-adjusted across 49 configs, p = 1.0. **No Session-12 strategy is snooping-robust; none displaces the existing top-3.** (`results/s12_reality_check.json`.)

## 6. Conclusion

Session 12 widened the search by 25 strategy families and found **no new edge.** Every honest backtest is null or negative; the social-sentiment ideas could not be tested at all for lack of free history; the unified capital manager — the session's most ambitious piece — does not beat equal-weight out-of-sample. This is a strong corroboration of the main paper rather than a refutation: across day-trading patterns, statistical arbitrage, alternative data, market-structure signals, and an LLM meta-allocator, **the marketed sources of edge still do not beat simple baselines, transaction costs still dominate high-frequency signals, and 1/N remains hard to beat.** The breadth of the negative result is itself the contribution.
