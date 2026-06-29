# Strategy Audit Scoreboard — Faithful Extraction

Mechanical compilation of every recorded strategy metric in the repo. Machine-readable companion: `results/full_strategy_audit.json` (160 rows). Every number is read from a cited source file; nothing is estimated or interpolated.

## Methodology / honesty caveats

- **In-sample (IS) vs out-of-sample (OOS).** IS = development data through 2023-12-29 (long-term daily runs span 1980/1993-2023; intraday and most alt-data windows are 2020-2023 or similar, all pre-2024). **OOS = 2024-01-01 onward** (the hold-out, ~594-595 trading days to 2026-05), sourced ONLY from `phase_e.json`, `capital_manager_oos.json`, and `capital_manager_variants_oos.json`. `phase_d.json`, `module_*.json`, `bear_windows.json`, `*_insample.json`, `master_comparison.json` are IS. No IS number is relabelled OOS.
- **The OOS window is a single bull regime with no crisis.** The signals here are drawdown-reducers; a no-crash hold-out cannot reward them, so OOS underperformance vs buy & hold is expected and is NOT evidence the signals are broken (F19).
- **Multiple-comparison correction matters.** ~49 module-level configs (100+ internal variants) were searched. White's Reality Check / Bonferroni results: mean-return RC `p=1.000` over 24 configs (`multiple_comparison.json`); risk-adjusted Calmar RC `p=0.318` for the best config Combo 1 (`multiple_comparison_riskadj.json`, F23b); S12 sector-rotation Bonferroni `p=1.0` (`s12_reality_check.json`); S13 variant RC `p=0.924` (`s13_reality_check.json`, F70). **No config is snooping-robust.**
- **`total_return` units (raw from source).** Multi-decade daily runs store a growth *multiple* (e.g. `357.86` = +35,786%); 2020-2023 / short-window runs store a *fraction* (e.g. `0.11` = +11%, `-0.999` = -99.9%). Tables below show Calmar/Sharpe/trades, which are unit-free.
- **Day-trading patterns (modules 36-42)** are shown at the locked-engine realistic cost (15 bps = 0.1% commission + 0.05% slippage); the bracketed `0bps Sharpe` in the JSON `desc` is the zero-cost diagnostic (several look promising pre-cost; all collapse after costs).
- **Verdicts:** `reference` (baseline), `null` (no robust edge / ~baseline / in-sample-suggestive-but-not-snooping-robust), `negative` (clearly underperforms or cost-destroyed), `blocked-scaffold` (no historical data, no backtest). **Zero rows are `validated-edge`** — no marketed signal beats simple baselines OOS after correction.

## Reference baselines (buy & hold, 1/N)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| buyhold | AAPL | 0.231 | 0.526 |  |  | 1 | reference |
| buyhold | GE | 0.099 | 0.288 | 2.561 | 1.397 | 1 | reference |
| buyhold | SPY | 0.180 | 0.384 | 1.206 | 1.105 | 1 | reference |
| buyhold-intraday | AAPL | 0.798 | 0.777 |  |  | 1 | reference |
| buyhold-intraday | GE | 0.281 | 0.465 |  |  | 1 | reference |
| buyhold-intraday | SPY | 0.338 | 0.422 |  |  | 1 | reference |

## EDGAR 8-K signals (daily)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 01a | AAPL | 0.183 | 0.446 | 0.572 | 0.603 | 197 | null |
| 01a | GE | 0.159 | 0.329 | 1.332 | 0.906 | 232 | null |
| 01b | AAPL | 0.180 | 0.440 |  |  |  | null |
| 01b | GE | 0.160 | 0.330 |  |  |  | null |
| 01c-i | AAPL | 0.181 | 0.443 |  |  | 191 | null |
| 01c-i | GE | 0.158 | 0.326 |  |  | 231 | null |
| 01c-ii | AAPL | 0.181 | 0.444 |  |  | 194 | null |
| 01c-ii | GE | 0.158 | 0.327 |  |  | 231 | null |
| 01c-iii | AAPL | 0.169 | 0.422 |  |  | 193 | null |
| 01c-iii | GE | 0.155 | 0.319 |  |  | 229 | null |
| 04 | AAPL | 0.179 | 0.439 |  |  | 193 | null |
| 04 | GE | 0.158 | 0.326 |  |  | 231 | null |
| 01a-ablation:freq_only | GE | 0.158 | 0.327 |  |  | 231 | null |
| 01a-ablation:sentiment_only | GE | 0.149 | 0.337 |  |  | 109 | null |
| 01a-universe | C | 0.077 | 0.163 |  |  | 312 | null |
| 01a-universe | BAC | 0.081 | 0.221 |  |  | 298 | null |
| 01a-universe | WFC | 0.130 | 0.288 |  |  | 249 | null |
| 01a-universe | F | 0.038 | 0.105 |  |  | 321 | null |
| 01a-universe | AAL | -0.132 | -0.106 |  |  | 164 | negative |
| 01a-universe | DAL | 0.032 | 0.064 |  |  | 127 | null |
| 01a-universe | CCL | 0.050 | 0.185 |  |  | 180 | null |

## Keyword / EDGAR-ML classifier studies

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 12b-edgar-expanded | universe |  |  |  |  |  | negative |

## Technical (daily)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 02a | AAPL | 0.141 | 0.386 | 0.183 | 0.203 | 229 | null |
| 02a | GE | 0.106 | 0.193 |  |  | 378 | null |
| 02a | SPY | 0.256 | 0.380 | 1.103 | 1.013 | 115 | null |
| 02b | AAPL | 0.008 | 0.063 |  |  | 457 | negative |
| 02b | GE | 0.026 | 0.012 |  |  | 710 | negative |
| 02b | SPY | 0.064 | -0.000 |  |  | 351 | negative |
| 02c | AAPL | 0.144 | 0.300 |  |  | 401 | negative |
| 02c | GE | -0.005 | -0.330 |  |  | 539 | negative |
| 02c | SPY | -0.001 | -0.698 |  |  | 223 | negative |

## Multi-source news sentiment (daily)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 03-edgar | AAPL | 0.229 | 0.524 |  |  | 4 | null |
| 03-news | AAPL | 0.224 | 0.517 |  |  | 83 | null |
| 03-all | AAPL | 0.222 | 0.512 |  |  | 81 | null |
| 09 | AAPL | 0.213 | 0.500 |  |  | 121 | null |
| 09 | GE | 0.092 | 0.268 |  |  | 45 | null |

## Intraday technicals (1-min, 2020-2023)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 05 | AAPL | -0.822 | -17.499 |  |  | 4914 | negative |
| 05 | GE | -0.864 | -13.943 |  |  | 5690 | negative |
| 05 | SPY | -0.770 | -17.235 |  |  | 4337 | negative |
| 07 | AAPL | -0.821 | -17.353 |  |  | 4933 | negative |

## Intraday news overlays (1-min, 2020-2023)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 06 | AAPL | 0.548 | 0.604 |  |  | 46 | null |
| 10 | AAPL | -0.503 | -2.551 |  |  | 2098 | negative |

## Day-trading patterns (1-min, 2020-2023)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 19 | AAPL | -0.375 | -1.744 |  |  | 1490 | negative |
| 19 | GE | -0.325 | -1.436 |  |  | 1308 | negative |
| 19 | SPY | -0.535 | -4.593 |  |  | 2011 | negative |
| 20 | AAPL | -0.816 | -9.616 |  |  | 5011 | negative |
| 20 | GE | -0.864 | -7.542 |  |  | 5918 | negative |
| 20 | SPY | -0.763 | -11.265 |  |  | 4145 | negative |
| 21 | AAPL | -0.264 | -4.738 |  |  | 150 | negative |
| 21 | GE | -0.271 | -4.050 |  |  | 166 | negative |
| 21 | SPY | -0.155 | -3.248 |  |  | 40 | negative |
| 22-gap_and_go | AAPL | -0.234 | -2.184 |  |  | 176 | negative |
| 22-gap_and_go | GE | -0.185 | -1.424 |  |  | 236 | negative |
| 22-gap_and_go | SPY | 0.192 | -1.278 |  |  | 26 | negative |
| 22-gap_fill | AAPL | -0.285 | -3.110 |  |  | 350 | negative |
| 22-gap_fill | GE | -0.319 | -3.350 |  |  | 550 | negative |
| 22-gap_fill | SPY | -0.243 | -3.363 |  |  | 104 | negative |
| 23 | AAPL | -0.816 | -9.552 |  |  | 4632 | negative |
| 23 | GE | -0.864 | -8.806 |  |  | 5531 | negative |
| 23 | SPY | -0.762 | -11.050 |  |  | 4077 | negative |
| 36 | AAPL | -0.435 | -2.977 |  |  | 1284 | negative |
| 36 | GE | -0.409 | -1.953 |  |  | 1530 | negative |
| 36 | SPY | -0.360 | -3.030 |  |  | 541 | negative |
| 37 | AAPL | -0.815 | -7.004 |  |  | 5065 | negative |
| 37 | GE | -0.863 | -5.127 |  |  | 5706 | negative |
| 37 | SPY | -0.762 | -8.617 |  |  | 4314 | negative |
| 38 | AAPL | -0.354 | -1.539 |  |  | 1386 | negative |
| 38 | GE | -0.338 | -1.374 |  |  | 1235 | negative |
| 38 | SPY | -0.485 | -3.800 |  |  | 1718 | negative |
| 39 | AAPL | -0.819 | -8.460 |  |  | 4936 | negative |
| 39 | GE | -0.864 | -6.020 |  |  | 5473 | negative |
| 39 | SPY | -0.770 | -9.827 |  |  | 4176 | negative |
| 40 | AAPL | -0.281 | -1.664 |  |  | 1055 | negative |
| 40 | GE | -0.188 | -1.026 |  |  | 994 | negative |
| 40 | SPY | -0.370 | -3.350 |  |  | 1120 | negative |
| 41 | AAPL | -0.447 | -8.029 |  |  | 1212 | negative |
| 41 | GE | -0.556 | -9.337 |  |  | 2164 | negative |
| 41 | SPY | -0.453 | -14.715 |  |  | 1285 | negative |
| 42 | AAPL | -0.836 | -28.606 |  |  | 5096 | negative |
| 42 | GE | -0.866 | -25.947 |  |  | 5638 | negative |
| 42 | SPY | -0.765 | -29.912 |  |  | 4166 | negative |

## Alternative data

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 14-momentum | AAPL | 0.187 | 0.219 |  |  | 521 | null |
| 14-contrarian | AAPL | 0.478 | 0.512 |  |  | 869 | null |
| 14-momentum | GE | 0.350 | 0.388 |  |  | 546 | null |
| 14-contrarian | GE | -0.131 | -0.290 |  |  | 102 | negative |
| 14-momentum | TSLA | 0.298 | 0.419 |  |  | 519 | null |
| 14-contrarian | TSLA | 0.495 | 0.610 |  |  | 753 | null |
| 14-momentum | NVDA | -0.021 | 0.018 |  |  | 230 | negative |
| 14-contrarian | NVDA | 0.933 | 0.807 |  |  | 911 | null |
| 15 | GE | -0.080 | -0.923 |  |  | 20 | negative |
| 15 | F | 0.001 | -0.604 |  |  | 6 | negative |
| 15 | AAPL |  |  |  |  |  | null |
| 16-bearish_high | 14-name-universe |  | 0.155 |  |  |  | null |
| 16-contrarian_high | 14-name-universe |  | -0.176 |  |  |  | negative |
| 16-bearish_rising | 14-name-universe |  | 0.178 |  |  |  | null |
| 16-contrarian_rising | 14-name-universe |  | -0.184 |  |  |  | negative |
| 18 | NVDA | 0.593 | 0.874 |  |  |  | null |

## Statistical arbitrage

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 24 | KO/PEP | -0.022 | -0.863 |  |  | 79 | negative |
| 24 | F/GM | 0.011 | -0.396 |  |  | 50 | negative |
| 24 | WMT/TGT | 0.005 | -0.346 |  |  | 83 | negative |
| 24 | JPM/BAC | -0.035 | -0.487 |  |  | 90 | negative |
| 24 | XOM/CVX | -0.015 | -0.840 |  |  | 88 | negative |
| 24 | AAPL/MSFT | 0.044 | -0.217 |  |  | 85 | negative |
| 24 | UPS/FDX | -0.026 | -0.564 |  |  | 79 | negative |
| 24 | HD/LOW | 0.130 | -0.363 |  |  | 89 | negative |
| 24-portfolio | 8-pairs | 0.035 | -1.291 |  |  |  | negative |
| 25 | SPY-basket | -0.098 | -1.256 |  |  | 50 | negative |
| 26 | 11-sector | 0.149 | 0.276 |  |  | 201 | null |
| 27 | energy {XOM,CVX,COP} | -0.043 | -0.774 |  |  |  | negative |
| 27 | banks {JPM,BAC,C} | -0.040 | -0.911 |  |  |  | negative |
| 27 | beverages {KO,PEP,MNST} | -0.031 | -0.911 |  |  |  | negative |
| 28 | XLK->SMH | -0.197 | -1.214 |  |  | 1757 | negative |

## Market-structure concepts + Claude agent layer

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 32 | SPY | 0.036 | -0.300 |  |  | 741 | negative |
| 33-vix_gate_bh | SPY | 0.112 | 0.222 |  |  | 165 | negative |
| 33-vix_gate_02a | SPY | 0.263 | 0.281 |  |  | 193 | negative |
| 34 | SPY | -0.096 | -0.665 |  |  |  | negative |
| 35 | SPY | 0.043 | -0.069 |  |  |  | null |
| phaseC:agent_edgar | GE |  | 0.000 |  |  | 0 | null |
| phaseC:agent_momentum | GE | 0.094 | -0.040 |  |  | 13 | negative |
| phaseC:agent_news | GE | 0.011 | -0.448 |  |  | 5 | negative |
| phaseC:agent_press | GE | 0.093 | -0.016 |  |  | 7 | negative |
| phaseC:agent_intraday | GE | -0.035 | -0.522 |  |  | 6 | negative |
| phaseC:agent_meta | GE | 0.075 | -0.092 |  |  | 9 | negative |
| combo3_all_agents | GE | 0.055 | -0.373 |  |  |  | negative |
| 08 | AAPL/GE |  |  |  |  |  | blocked-scaffold |

## Social-sentiment scaffolds (forward-only)

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| 11 | universe |  |  |  |  |  | blocked-scaffold |
| 12 | universe |  |  |  |  |  | blocked-scaffold |
| 13 | universe |  |  |  |  |  | blocked-scaffold |
| 17 | universe |  |  |  |  |  | blocked-scaffold |
| 29 | universe |  |  |  |  |  | blocked-scaffold |
| 30 | universe |  |  |  |  |  | blocked-scaffold |
| 31 | universe |  |  |  |  |  | blocked-scaffold |
| 43 | universe |  |  |  |  |  | blocked-scaffold |
| 44 | universe |  |  |  |  |  | blocked-scaffold |

## Portfolio / capital allocation

| module | ticker | IS Calmar | IS Sharpe | OOS Calmar | OOS Sharpe | trades | verdict |
|---|---|---|---|---|---|---|---|
| combo1:equal | portfolio | 0.295 | 0.361 | 1.333 | 1.053 |  | null |
| combo1:risk_parity | portfolio | 0.171 | 0.300 |  |  |  | null |
| combo1:kelly | portfolio | 0.212 | 0.323 |  |  |  | null |
| combo4:equal | portfolio | 0.454 | 0.526 |  |  |  | null |
| combo4:risk_parity | portfolio | 0.437 | 0.531 |  |  |  | null |
| combo4:kelly | portfolio | 0.472 | 0.544 |  |  |  | null |
| capital_manager | portfolio | 0.324 | 0.617 | 1.060 | 0.924 |  | null |
| equal_weight_1N | portfolio | 0.270 | 0.578 | 1.038 | 0.986 |  | reference |
| risk_parity_8sleeve | portfolio | 0.245 | 0.451 |  |  |  | null |
| kelly_8sleeve | portfolio | 0.259 | 0.587 |  |  |  | null |
| variant:v2_diverse_assets | portfolio | 0.314 | 0.404 | 1.655 | 1.049 |  | null |
| variant:v3_consensus_gating | portfolio | 0.331 | 0.582 | 0.993 | 0.931 |  | null |
| variant:v4_regime_conditional | portfolio | 0.240 | 0.515 | 1.125 | 1.054 |  | null |
| variant:v5_drawdown_overlay_05 | portfolio | 0.233 | 0.397 | 0.610 | 0.738 |  | null |
| variant:v5_drawdown_overlay_10 | portfolio | 0.221 | 0.429 | 0.979 | 0.853 |  | null |
| variant:v5_drawdown_overlay_15 | portfolio | 0.253 | 0.525 | 0.868 | 0.865 |  | null |
| variant:v5_drawdown_overlay_20 | portfolio | 0.366 | 0.565 | 0.953 | 0.898 |  | null |
| variant:v6_vol_target | portfolio | 0.459 | 0.603 | 1.110 | 0.930 |  | null |
| variant:v7_min_variance | portfolio | 0.265 | 0.421 | 1.024 | 1.001 |  | null |
| variant:v8_narrative_aware | portfolio |  |  |  |  |  | blocked-scaffold |

## What beats buy-and-hold OOS?

OOS buy & hold Calmar by ticker (`phase_e.json`): **SPY 1.2061**, **GE 2.5606**, AAPL (not recorded OOS). Portfolio baseline = equal-weight 1/N OOS Calmar **1.0377** (`capital_manager_oos.json`).

**Single-ticker strategies beating their OWN ticker's B&H OOS Calmar:** none.

- 02a-SPY OOS Calmar 1.103 < SPY B&H 1.206 — does **not** beat.
- 01a-GE OOS Calmar 1.332 < GE B&H 2.561 — does **not** beat.
- 01a-AAPL 0.572, 02a-AAPL 0.183 — far below any baseline; AAPL B&H OOS not recorded.

**Portfolio strategies exceeding the 1/N baseline OOS Calmar (1.0377):**

| strategy | OOS Calmar | OOS Sharpe | vs 1/N | snooping-robust? |
|---|---|---|---|---|
| combo1:equal | 1.333 | 1.053 | +0.296 | NO — Calmar-diff RC p=0.318 (F23b); OOS<single-name B&H |
| capital_manager | 1.060 | 0.924 | +0.022 | NO — OOS Sharpe 0.924 < 1/N 0.986 (F52); fails on Sharpe |
| variant:v2_diverse_assets | 1.655 | 1.049 | +0.617 | NO — White's RC p=0.924 over the 10-config S13 search (F70); none beats 1/N |
| variant:v4_regime_conditional | 1.125 | 1.054 | +0.087 | NO — White's RC p=0.924 over the 10-config S13 search (F70); none beats 1/N |
| variant:v6_vol_target | 1.110 | 0.930 | +0.072 | NO — White's RC p=0.924 over the 10-config S13 search (F70); none beats 1/N |

Every portfolio config that edges 1/N on OOS **Calmar** is flagged NOT snooping-robust: the capital manager (v1) actually **loses to 1/N on OOS Sharpe** (0.924 < 0.986, F52); no S13 variant survives White's Reality Check (RC p=0.924, F70); and Combo 1's risk-adjusted advantage is not significant after correction (Calmar-diff RC p=0.318, F23b). None beats a single-name buy & hold OOS. **Net: nothing robustly beats the baselines OOS.**

## Blocked / scaffold-only (no backtest)

- **08** (concept): module_08 press releases (no free historical PR wire; B3)
- **11** (sentiment-social): module_11 YouTube (no time-faithful archive)
- **12** (sentiment-social): module_12 Reddit/WSB (Pushshift dead post-2023)
- **13** (sentiment-social): module_13 StockTwits (history paid; keyless 403)
- **17** (sentiment-social): module_17 Instagram/TikTok (no free content API)
- **29** (sentiment-social): module_29 crowd-capitulation (depends on blocked social)
- **30** (sentiment-social): module_30 influencer-pump fade (blocked social)
- **31** (sentiment-social): module_31 sentiment-divergence (retail history absent)
- **43** (sentiment-social): module_43 narrative-aware (Claude reads crowd; forward-only)
- **44** (sentiment-social): module_44 cross-platform euphoria fade (forward-only)
- **variant:v8_narrative_aware** (portfolio): capital-manager variant v8 (narrative-aware; un-backtestable scaffold)

All scaffolds raise rather than fabricate; they need forward real-time collection (social sources) or a paid wire/PCR feed (press releases, real put/call) before any backtest exists.
