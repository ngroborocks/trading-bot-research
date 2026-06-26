# In-Sample vs Out-of-Sample

**Nothing overfit** -- every strategy that was decent in-sample stayed decent OOS -- but the 2024-2026 hold-out was a bull market (buy&hold Sharpe 1.1-1.4) that cannot test the drawdown-reduction edge. Combo 1 equal generalized best (Calmar 0.29 -> 1.33, lowest OOS DD -19.0%). The F19b bear sub-period analysis DOES isolate the edge: GFC EDGAR cut GE -82.7% -> -27.4% (+55.4pp).

## In-sample vs out-of-sample (per strategy)

| Strategy | IS Sharpe | IS Calmar | OOS Sharpe | OOS Calmar |
|---|---|---|---|---|
| 02a_SPY_momentum | 0.38 | 0.26 | 1.01 | 1.10 |
| 02a_AAPL_momentum | 0.39 | 0.14 | 0.20 | 0.18 |
| 01a_GE_edgar | 0.33 | 0.16 | 0.91 | 1.33 |
| 01a_AAPL_edgar | 0.45 | 0.18 | 0.60 | 0.57 |
| buyhold_SPY | 0.38 | 0.18 | 1.11 | 1.21 |
| buyhold_GE | 0.29 | 0.10 | 1.40 | 2.56 |
| combo1_equal | 0.36 | 0.29 | 1.05 | 1.33 |

IS window covers the dotcom/GFC/COVID-bearing development period; OOS is the 2024-2026 hold-out (~594-595 trading days per strategy).

## Bear sub-periods (F19b): max drawdown vs buy & hold

| Bear window | Strategy | Total return | Max DD | Buy&hold DD | DD delta (pp) |
|---|---|---|---|---|---|
| Dotcom (2000-01..2002-12) | 01a_edgar_GE | -31.1% | -46.2% | -61.9% | +15.6 |
| Dotcom | 02a_momentum_SPY | -6.5% | -13.2% | -47.5% | +34.3 |
| Dotcom | combo_equalweight | -18.1% | -28.5% | -54.1% | +25.6 |
| GFC (2007-10..2009-06) | 01a_edgar_GE | -24.8% | -27.4% | -82.7% | +55.4 |
| GFC | 02a_momentum_SPY | -14.5% | -15.5% | -55.2% | +39.7 |
| GFC | combo_equalweight | -18.4% | -19.8% | -71.2% | +51.4 |
| COVID (2020-02..2020-06) | 01a_edgar_GE | -15.8% | -21.8% | -58.2% | +36.5 |
| COVID | 02a_momentum_SPY | -13.4% | -33.7% | -33.7% | +0.0 |
| COVID | combo_equalweight | -14.2% | -27.7% | -44.3% | +16.6 |

## Reading

The hold-out confirms no overfit: strategies that looked decent in-sample held up out-of-sample, and Combo 1 equal generalized best, lifting Calmar from 0.29 to 1.33 with the lowest OOS drawdown (-19.0%). However, the 2024-2026 hold-out was a broad bull market -- buy & hold posted Sharpe 1.1-1.4 over the period -- so it cannot test the strategies' core claim of reducing drawdowns, since there was no large drawdown to reduce. The F19b bear sub-period analysis is what actually isolates that edge: in the GFC, EDGAR on GE cut the drawdown from -82.7% to -27.4% (+55.4pp), and the combo cut GE+SPY 50/50 from -71.2% to -19.8% (+51.4pp). The one clear failure is momentum in the COVID flash crash, where the move was too fast for the signal to act and the drawdown matched buy & hold exactly (-33.7% vs -33.7%, +0.0pp).

## Charts

- `charts/comparison/in_sample_vs_oos.png`
- `charts/drawdowns/01a_GE_GFC.png`
- `charts/sub_periods/gfc_2008_2009.png`
