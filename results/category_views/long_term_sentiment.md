# Category view: Long-term EDGAR / news / sentiment

**Six EDGAR text methods all converge to the identical GE max drawdown -57.1% (vs buy&hold -85.5%); the edge is a filing-frequency-spike detector, not sentiment. Best classifier (TF-IDF macro-F1 0.351) trades no better; even Claude reasoning loses to keywords. Multi-source news adds nothing (AAPL or GE).**

## Results

| Module | Ticker | Total return | Sharpe | Max drawdown | Calmar |
|---|---|---|---|---|---|
| buy&hold (ref) | GE | 153.6683 | 0.2881 | -0.8552 | 0.0992 |
| buy&hold (ref) | AAPL | 1738.0169 | 0.5261 | -0.8180 | 0.2312 |
| 01a (keyword) | GE | 215.4106 | 0.3289 | -0.5713 | 0.1588 |
| 01a (keyword) | AAPL | 357.8564 | 0.4463 | -0.8008 | 0.1828 |
| 01c-i (FinBERT fine-tuned) | GE | 208.8636 | 0.3263 | -0.5713 | 0.1578 |
| 01c-i (FinBERT fine-tuned) | AAPL | 340.4050 | 0.4434 | -0.8014 | 0.1810 |
| 01c-ii (DistilBERT) | GE | 209.7008 | 0.3267 | -0.5713 | 0.1580 |
| 01c-ii (DistilBERT) | AAPL | 341.1808 | 0.4435 | -0.8008 | 0.1812 |
| 01c-iii (Claude) | GE | 190.5656 | 0.3193 | -0.5713 | 0.1550 |
| 01c-iii (Claude) | AAPL | 233.8719 | 0.4218 | -0.8008 | 0.1688 |
| 04 (TF-IDF) | GE | 208.8636 | 0.3263 | -0.5713 | 0.1578 |
| 04 (TF-IDF) | AAPL | 316.6522 | 0.4392 | -0.8014 | 0.1786 |
| 03 (3-source news) | AAPL | 1320.1319 | 0.5124 | -0.8198 | 0.2215 |
| 09 (4-source news) | AAPL | 1037.3408 | 0.5004 | -0.8198 | 0.2135 |
| 09 (4-source news) | GE | 108.4123 | 0.2676 | -0.8552 | 0.0921 |

(01b, FinBERT zero-shot, has no row here; per Finding 08 it underperforms the 01a keyword baseline by ~4-5%.)

## Interpretation

On GE, every EDGAR text method — keyword (01a), fine-tuned FinBERT (01c-i), DistilBERT (01c-ii), Claude (01c-iii), and TF-IDF (04) — lands on the exact same -57.1% max drawdown, well below buy&hold's -85.5%, because the protective exit is driven by the shared filing-frequency-spike detector rather than by how the text is classified. Swapping in a more capable sentiment model only shifts total return and Sharpe by small amounts and never improves the drawdown: the best classifier on eval metrics (04 TF-IDF+LogReg, macro-F1 0.351) trades no better than keywords, and Claude reasoning (01c-iii) actually returns less than the keyword baseline on both tickers. Multi-source news aggregation adds nothing useful: on AAPL the 4-source 09 (1037.34%) trails the 3-source 03 (1320.13%) at a near-identical -82.0% drawdown, and on GE the 4-source 09 (108.41%, -85.5% drawdown) underperforms even buy&hold. The takeaway is that the entire edge of this category is a frequency-spike credit-event detector, and added classifier sophistication or news breadth does not move trading outcomes.

## Charts

- `charts/comparison/by_method_GE.png`
- `charts/equity_curves/all_strategies_GE.png`
- `charts/intuition/edgar_filing_frequency_overlay.png`
