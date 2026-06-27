# Session 13 Supplement — Pre-Registered Capital-Manager Variants, Universe Expansion, Day-Trading Patterns, Qualitative Social Media

*Supplement to the main paper — not part of the canonical manuscript. Findings 53–70.*

## Overview

Four objectives: (1) capital-manager variants with real rigor (pre-registration + single OOS pass + multiple-comparison correction); (2) qualitative social media (Claude reads the crowd's *narrative*, not just sentiment); (3) expand from 8 stocks toward the S&P 500; (4) more universal day-trading patterns. The honest result: **the rigorous core (variants) produced a clean, pre-registered negative — no portfolio variant beats naive 1/N out-of-sample — and the other three objectives ran into the expected data-availability walls (survivorship bias, no historical social data, no 500-ticker minute data), handled by documenting loudly rather than fabricating.**

## 1. Capital-manager variants — the rigorous core (F62–F70)

Designs were **pre-registered and committed before any OOS evaluation** (`paper/preregistration_s13.md`, commit `a464a52`), explicitly to attack F52's diagnosed overfit modes (performance-chasing, false diversification, selection bias). Seven variants over the 8 daily strategy sleeves (and, for v2, 6 asset-class ETFs): diverse-assets risk-parity (v2), consensus-gating (v3), regime-conditional (v4), drawdown-overlay ×4 thresholds (v5), vol-targeting (v6), min-variance (v7), narrative-aware (v8, un-backtestable scaffold).

**In-sample (F62–68):** v6 vol-target (Calmar 0.46) and v2 diverse-assets (MaxDD −27%) looked best; v1/v6 led on Sharpe (0.60–0.62).

**Out-of-sample, single pre-registered pass (F69):** the in-sample ranking **did not survive**. The in-sample leaders (v1, v6) fell to mid-pack; in-sample-mediocre v2/v4 led OOS. All OOS Sharpes clustered 0.74–1.05 (the 2024+ bull lifts everything). v2 had the best OOS risk profile (Calmar 1.66, MaxDD −10%) but only **tied** Combo 1 (1.05) on Sharpe.

**Multiple-comparison correction (F70):** White's Reality Check (stationary block bootstrap, 2000 resamples) of every config's OOS mean-return differential vs equal-weight gave **RC p = 0.924 — no config beats 1/N** after correcting for the 10-config search. v4 nominally beat the baselines on OOS Sharpe by a hair but **failed the reality check**. Per the locked win criterion (beat equal AND Combo 1 on OOS Sharpe AND survive RC at p<0.05): **NO variant wins.** The pre-registered prior is confirmed; DeMiguel-Garlappi-Uppal (2009) holds at variant scale.

This is the methodological highlight of the session: **pre-registration + a single OOS pass + reality check turned a tempting in-sample story (v6 Calmar 0.46!) into an honest null**, and prevented exactly the kind of overfit that F52 fell into.

## 2. Day-trading patterns 36–42 (F53–59)

Seven more universal patterns (cup&handle, inside/outside bar, HOD/LOD, liquidity sweep, power hour, three-bar, round-number), each backtested at **0bps and 15bps** to make the cost wall visible. Result: at 0bps a few show risk-adjusted promise (power-hour Sharpe 0.80–1.10 > buy&hold; HOD/LOD AAPL 0.92), but **none beats buy&hold on total return**, and at 15bps **all collapse** (−66% to −100%; round-number worst at Sharpe −30). Power-hour is the least-killed (lowest frequency, ~1000 trades) yet still −38/−69% at realistic costs. **Zero new tradable intraday edge after costs — frequency, not direction, decides (F13b/F22).** Only AAPL/GE/SPY have minute data; "full S&P 500 intraday" was not feasible.

## 3. Qualitative social media (F60–61) — forward-only

Built a pipeline where **Claude reads the crowd narrative**: `modules/live/narrative_core.py` returns {dominant_narrative, sentiment, conviction, euphoria_flag, capitulation_flag, notable_claims}; collectors for Reddit/StockTwits/YouTube/Twitter; signal modules 43 (narrative-aware BUY/SELL/HOLD, trend + contrarian) and 44 (cross-platform euphoria fade). **None is backtestable** — there is no free historical social data — so all are real-time-ready scaffolds with backtest guards that *raise* rather than fabricate. Live status: narrative_core (Claude) runs keyless-live; StockTwits keyless = HTTP 403 (Cloudflare); Reddit/YouTube-search need API keys not present; Twitter/snscrape is broken. **Forward accumulation (≥3–6 months) is required before any signal exists.**

## 4. Universe expansion (WS1)

`modules/universe_loader.py` loads the **current** S&P 500 (503 names); bulk daily OHLCV fetched for 502/503 (`fetch_bulk_ohlcv.py`). **Survivorship bias is severe and loudly flagged:** backtesting today's constituents over history conditions on survival; free point-in-time membership does not exist. The variants deliberately do *not* depend on the 500 single names (they allocate over sleeves + survivorship-free asset-class ETFs), so the bias does not contaminate the F62–70 results. Bulk EDGAR/Form-4 fetchers (`fetch_bulk_filings.py`) are built, validated, and **resumable**, but the full 500-ticker run is a multi-session job (SEC rate-limited ~10/s); ~23 EDGAR caches present so far.

## Limitations & open work (honest)

- **Survivorship bias** in the universe — any future universe-wide claim must use point-in-time membership (paid) or carry the caveat.
- **Social media is forward-only** — modules 43/44 (and S12's 11/12/13/17/29/30/31) need months of forward collection + API credentials (Reddit app, YouTube Data API) before they yield a backtest.
- **Bulk EDGAR/Form-4** — resumable infrastructure done; full S&P 500 fetch pending (multi-session).
- **W5.1 (move run_*.py → scripts/) deferred:** moving them breaks `from modules import …` and the documented `python run_x.py` invocation; not worth the breakage without a dedicated sys.path-shim refactor.
- **v8 narrative-aware** is designed and locked but un-evaluable until forward social data exists.

## Conclusion

Session 13 added rigor (pre-registration, reality check) and breadth (7 variants, 7 patterns, a forward social pipeline, a 500-name universe) — and **found no new edge**. The most ambitious, most carefully-tested piece (the capital-manager variants) confirms that **naive 1/N is not beaten out-of-sample** by risk-parity, regime-switching, vol-targeting, min-variance, drawdown overlays, or consensus gating. Combined with Sessions 11–12, the project's thesis is now corroborated across ~60 strategy configurations, three rigor regimes (adversarial review, multiple-comparison correction, pre-registration), and an out-of-sample hold-out: **the marketed sources of edge do not beat simple baselines; transaction costs dominate high-frequency signals; simple diversification is hard to beat.**
