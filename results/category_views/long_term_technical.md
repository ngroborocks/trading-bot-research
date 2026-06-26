# Category View: Long-Term Technical (Modules 02a / 02b / 02c)

**Headline:** 02a 12-1 momentum is the only signal that beats buy&hold risk-adjusted on its natural instrument (SPY: Calmar 0.26 vs 0.18, max DD -33.7% vs -54.7%). Mean reversion (02b) and ADX (02c) disappoint on trending equities (near-zero/negative Sharpe, high churn).

Modules: **02a** = 12-1 momentum, **02b** = mean reversion, **02c** = ADX trend filter. Tested on AAPL, GE, SPY against buy & hold.

## Results

| Ticker | Strategy | Total Return | Sharpe | Max DD | Calmar | Trades |
|--------|----------|-------------:|-------:|-------:|-------:|-------:|
| AAPL | buyhold | 1840.68x | 0.53 | -81.0% | 0.235 | 1 |
| AAPL | 02a momentum | 119.89x | 0.39 | -83.6% | 0.141 | 229 |
| AAPL | 02b mean-rev | 0.35x | 0.06 | -87.7% | 0.008 | 457 |
| AAPL | 02c ADX | 31.97x | 0.30 | -58.6% | 0.144 | 401 |
| GE | buyhold | 153.69x | 0.29 | -85.5% | 0.099 | 1 |
| GE | 02a momentum | 36.85x | 0.19 | -56.9% | 0.106 | 378 |
| GE | 02b mean-rev | 2.62x | 0.01 | -80.4% | 0.026 | 710 |
| GE | 02c ADX | -0.19x | -0.33 | -72.7% | -0.005 | 539 |
| SPY | buyhold | 17.22x | 0.38 | -54.7% | 0.180 | 1 |
| SPY | 02a momentum | 11.89x | 0.38 | -33.7% | 0.256 | 115 |
| SPY | 02b mean-rev | 1.43x | -0.00 | -45.6% | 0.064 | 351 |
| SPY | 02c ADX | -0.01x | -0.70 | -29.1% | -0.001 | 223 |

*Total return is multiple of capital (e.g. 17.22x = +1722%). Max DD and Calmar from `results/module_02.json`.*

## Interpretation

On SPY, 02a momentum is the standout: it trails buy & hold on raw return (11.89x vs 17.22x) but delivers a higher Calmar (0.256 vs 0.180) and cuts max drawdown from -54.7% to -33.7% while holding Sharpe essentially level (0.38), so the edge is purely risk-adjusted rather than return-additive. That advantage does not survive on single names — on AAPL and GE, 02a underperforms buy & hold on both return and Sharpe, with momentum's drawdown protection only partially intact (GE -56.9% vs -85.5%, but AAPL actually worse at -83.6%). Mean reversion (02b) and ADX (02c) are the clear disappointments across every instrument: 02b posts near-zero Sharpe everywhere (0.06 / 0.01 / -0.00) despite high win rates, churning through 351-710 trades, while 02c turns outright negative on GE and SPY (Sharpe -0.33 and -0.70) — both signals fight the persistent uptrend in equities and pay it back in commissions and slippage. Net: only 02a momentum, and only on a diversified index, earns its keep on a risk-adjusted basis.

## Charts

![02a momentum on SPY](charts/equity_curves/02a_momentum_SPY.png)
*02a momentum equity curve vs buy & hold on SPY.*

![All strategies on SPY](charts/equity_curves/all_strategies_SPY.png)
*All four strategies side by side on SPY.*

![Dotcom 2000-2002 sub-period](charts/sub_periods/dotcom_2000_2002.png)
*Behaviour through the 2000-2002 dotcom drawdown.*
