# Day Trading / Intraday View (AAPL)

**The transaction-cost frequency wall:** at 0.15%/fill, only the 46-trade news overlay (06: +106.6%, Sharpe 0.60) survived. The 1-minute technical strategy (05: -99.9%, 4,914 trades) and the combined (07) were wiped out by cost decay; and module 10's better second-level news timestamps made it WORSE (-92.2%, 2,098 trades) by inviting more trading. Trade frequency, not signal/data quality, decides intraday viability.

| Strategy | Total Return | Sharpe (corrected) | Max Drawdown | Calmar | Trades |
|---|---|---|---|---|---|
| Buy & Hold | +157.98% | 0.78 | -33.61% | 0.80 | 1 |
| 05 (1-min technical) | -99.90% | -17.50 | -99.90% | -0.82 | 4,914 |
| 06 (news overlay) | +106.64% | 0.60 | -36.39% | 0.55 | 46 |
| 07 (technical + news) | -99.89% | -17.35 | -99.89% | -0.82 | 4,933 |
| 10 (2nd-level news timestamps) | -92.15% | -2.55 | -93.81% | -0.50 | 2,098 |

Module 06, with only 46 trades, was the single intraday strategy to finish in positive territory (+106.6%), though it still trailed buy-and-hold (+158.0%) on both return and Sharpe. The two high-frequency strategies (05 and the combined 07) each placed roughly 4,900 trades and lost essentially all capital, with corrected Sharpe ratios below -17. Module 10 used more precise second-level news timestamps but, because that precision enabled 2,098 trades versus module 06's 46, it ended at -92.2% — better data made the result worse. Across all four, outcome tracked trade count rather than signal or data quality.

**Cost-decay note:** at 0.15% round-trip drag per fill, the compounding floor for module 05 is approximately (0.9985)^4914 ≈ 0.0006, i.e. roughly a -99.9% loss from transaction costs alone, before any directional P&L. This is why the high-frequency strategies are mathematically unable to survive at this cost level.

**Charts:** No intraday-specific comparison chart exists for this category. (`charts/comparison/in_sample_vs_oos.png` covers the daily in-sample vs. out-of-sample analysis and is not relevant to this intraday view.) The table above is the canonical summary.
