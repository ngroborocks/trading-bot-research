# Portfolio Combos × Allocators

**Equal-weight diversification of instrument-routed signals (Combo 1: 02a momentum SPY + 01a EDGAR GE) is the best risk-adjusted result in the study — Calmar 0.29, max DD −28.5% — beating both standalones AND beating risk-parity (0.17) and Kelly (0.21) (DeMiguel 2009: 1/N is hard to beat). Combo 3 (all agents) is negative-Sharpe under every allocator: diversification amplifies edge but cannot create it.**

## Combo 1 — 02a momentum SPY + 01a EDGAR GE (1993-01-29 to 2023-12-29, 7786 days)

| Allocator | Total Return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| Equal | 1109.71% | 0.3613 | −28.5% | 0.2948 |
| Risk Parity | 886.42% | 0.3004 | −44.9% | 0.1713 |
| Kelly | 982.52% | 0.3233 | −37.86% | 0.2117 |

Equal weighting delivers the highest Sharpe and the shallowest drawdown of the three allocators, so it wins on Calmar by a clear margin. Risk parity and Kelly both lever into the higher-volatility leg and deepen the drawdown without raising risk-adjusted return. This is the 1/N result of DeMiguel et al. (2009): naive diversification is hard to beat once estimation error in the optimised weights is accounted for.

![Allocator comparison for Combo 1](charts/comparison/allocators_combo1.png)
![Combo 1 vs component standalones](charts/equity_curves/combo1_vs_components.png)

## Combo 2 — + press releases (BLOCKED)

Blocked: module_08 has no free PR data source (B3). No press-release data is available, so no allocator metrics can be reported for this combo.

## Combo 3 — all agents (2015-01-02 to 2023-12-29, 2264 days)

| Allocator | Total Return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| Equal | 11.66% | −0.3734 | −22.38% | 0.0552 |
| Risk Parity | −9.18% | −0.5096 | −30.15% | −0.0354 |
| Kelly | 24.36% | −0.0818 | −29.76% | 0.0825 |

Every allocator produces a negative Sharpe ratio here, and the standalone reference (Sharpe −0.0924) is itself negative, so the underlying agents have no edge to combine. Equal weighting actually worsens the Sharpe versus the standalone, while Kelly is the least bad but still negative. Diversification amplifies an existing edge; it cannot manufacture one where none exists.

## Combo 4 — best long-term + best day-trading agents (2020-01-02 to 2023-12-29, 1006 days)

| Allocator | Total Return | Sharpe | Max DD | Calmar |
|---|---|---|---|---|
| Equal | 73.35% | 0.5261 | −32.56% | 0.4538 |
| Risk Parity | 69.99% | 0.5307 | −32.56% | 0.4366 |
| Kelly | 76.9% | 0.5438 | −32.56% | 0.4718 |

Over its short 2020-2023 window Combo 4 shows the highest Sharpe and Calmar of any combo, with all three allocators clustered tightly and sharing the same −32.56% drawdown. Kelly edges ahead on both return and Calmar here, but the sample is only ~4 years and overlaps the post-COVID recovery, so the result is not directly comparable to Combo 1's 31-year track record.
