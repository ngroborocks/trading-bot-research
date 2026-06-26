## Section 2. Methodology

### 2.1 The Single-Engine Fair-Test Principle

Every result in this study — each single-strategy module, the LLM-agent layer, and
the portfolio-allocation layer — is produced by one `BacktestEngine` instance with
identical parameters: `initial_capital = 100000`, `commission = 0.001` (0.1% per
fill), and `slippage = 0.0005` (0.05% per fill). These parameters are never altered
between strategy runs, so all comparisons are apples-to-apples. The engine's fill
model applies slippage symmetrically against the trader: an order at price $p$ with
trade direction $d \in \{+1, -1\}$ (buy/sell) executes at

$$
p_{\text{fill}} = p \cdot (1 + d \cdot \text{slippage}),
$$

and commission is then charged on notional, so a buy pays `fill * (1 + commission)`
per share and a sell receives `fill * (1 - commission)`. The combined round-trip
friction is therefore 0.15% per fill (0.1% commission + 0.05% slippage). This
fixed cost structure is the lever behind a principal intraday finding
(Section 3.5; Findings 13b, 16): at 0.15% per fill, the survival factor
$(1 - 0.0015)^N$ decays so fast that trade frequency $N$, not signal quality,
governs intraday viability.

### 2.2 No-Look-Ahead Design

The engine enforces causality structurally. At bar $i$ the strategy function
receives only the slice `data[:i+1]` (`data.iloc[:i+1]`); it can never see future
bars. All technical signals are pre-computed and then `.shift(1)`'d, so a signal
derived from bar $i$ can only act on bar $i+1$. News- and filing-based signals use
only items time-stamped strictly before the decision date — the EDGAR
frequency-spike z-score and FinBERT sentiment at bar $i$ aggregate only documents
published before bar $i$. The portfolio allocators (Section 5) compute weights
from trailing 60-day statistics and `.shift(1)` them as well. No strategy uses
contemporaneous or future information.

### 2.3 Hold-Out Discipline

All data with index date $\geq$ 2024-01-01 is reserved as an out-of-sample test set
and is untouched during development. `data_loader.load()` strips the hold-out by
default, and `BacktestEngine.run()` raises a `ValueError` if it receives any row
from the hold-out period unless `allow_holdout=True` is passed explicitly. This
guard was lifted only in Phase E (out-of-sample evaluation, Finding 19), where the
top daily strategies were re-run as continuous causal backtests and the equity
curves split at 2024-01-01. The hold-out window spans 2024-01-02 to 2026-05-15
(approximately 594–595 trading days).

### 2.4 Metrics

The engine computes the following metrics from the equity curve $E_t$
(`calculate_metrics`, with annual risk-free rate $r_f = 0.04$):

| Metric | Definition |
|---|---|
| Total return | $E_T / E_0 - 1$ |
| Annualised return | $(1 + \text{total return})^{252/n} - 1$, for $n$ bars |
| Sharpe ratio | $\dfrac{\overline{r_t - r_f/252}}{\sigma(r_t - r_f/252)} \cdot \sqrt{252}$ |
| Max drawdown | $\min_t \dfrac{E_t - \max_{s \le t} E_s}{\max_{s \le t} E_s}$ |
| Calmar ratio | $\dfrac{\text{annualised return}}{\lvert \text{max drawdown} \rvert}$ |
| Win rate | fraction of round-trip trade P&L $> 0$ |

where $r_t$ is the per-bar return $E_t / E_{t-1} - 1$. The Sharpe ratio subtracts a
per-bar slice of the risk-free rate ($r_f / 252$) from each return and annualises by
$\sqrt{252}$; the Calmar ratio is annualised return divided by the absolute max
drawdown.

### 2.5 Intraday-Metrics Correction

The engine hard-codes 252 periods per year in its annualisation and Sharpe
calculation, which is correct for daily bars but wrong for 1-minute bars. On minute
data it subtracts a daily-sized risk-free increment from each *minute* return,
making even a $+158.0\%$ buy-and-hold show a negative Sharpe. Per Finding 13b, the
intraday Sharpe and Calmar are therefore recomputed in the runner with
$\text{bars\_per\_year} = 252 \times 390 \approx 98{,}280$ (390 regular-trading-hours
minutes per session). The engine's `total_return` and `max_drawdown` are
scale-free and remain valid as reported; only the risk-adjusted ratios are
recomputed for intraday modules.

### 2.6 Data Sources

| Source | Coverage | Notes |
|---|---|---|
| OHLCV (yfinance) | AAPL, GE, SPY | split-adjusted (`auto_adjust`); max history |
| EDGAR 8-Ks | AAPL 232, GE 361 | exact filing dates, SEC event language |
| GDELT news | 3.2k docs (AAPL) | headline-only; AAPL-only cache |
| NYT news | 2.6k docs (AAPL) | AAPL-only cache |
| Benzinga news | AAPL 14,197, GE 1,416, SPY 39,067 | second-level timestamps (Alpaca News API) |
| 1-minute bars | AAPL, GE, SPY | ~390k RTH bars/ticker, 2020-2023, split-adjusted |

Daily OHLCV histories begin 1962/1980/1993 depending on ticker. The 1-minute bars
required two corrections (Finding 13b): Alpaca returns raw prices by default, so
`Adjustment.ALL` was set to repair AAPL's 4:1 split (which had appeared as a $-75\%$
crash) and GE's reverse split; bars were then localised to tz-naive US/Eastern and
filtered to regular trading hours (09:30-16:00) for session-anchored VWAP. The
GDELT and NYT caches exist for AAPL only, which confines the multi-source news
modules (03, 09) to AAPL on the news side; module 09 on GE was therefore run on
EDGAR + Benzinga only (Finding 11b).

### 2.7 Train/Test Temporal Split and Compute

For the supervised EDGAR text models (module 01c FinBERT/DistilBERT, module 04
TF-IDF+LogReg), 232 AAPL 8-Ks were labelled by forward 30-trading-day return,
bucketed at $\pm 5\%$ into bearish/neutral/bullish; 208 were labelled after dropping
filings without 30 future bars, with distribution 40 bearish / 67 neutral / 101
bullish. To avoid look-ahead in model selection, the split is temporal rather than
random: filings before 2016-01-01 form the training set (136 examples) and 2016-2023
the evaluation set (72 examples). All transformer training and inference ran on a
single NVIDIA RTX 4070 Ti via `CUDA_VISIBLE_DEVICES=1` (cuda:1); the second GPU
was masked off by a hard project rule.

### 2.8 Honest Limitations of the Design

The design choices above prioritise comparability and causal honesty over breadth,
and three limitations follow directly. First, the universe is three hand-picked
tickers (AAPL, GE, SPY), so survivorship and selection effects are not controlled.
Second, the supervised EDGAR label set is small (208 labels, 40 bearish), which caps
what any classifier can learn (Findings 09, 12). Third, the multi-source news
evidence is AAPL-heavy because GDELT/NYT were never fetched for GE, leaving the
"do more sources help on a credit-event stock?" question only partially answered
(Finding 11b). These constraints are carried forward explicitly into the Discussion.

---

