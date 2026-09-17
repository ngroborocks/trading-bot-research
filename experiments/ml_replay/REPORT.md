# ML replay backtest at 0.05× — is it the hardware or the model?

Run 2026-09-16 on the RTX 4070 Ti (cuda:1; the 5090 was masked per repo rules) with the Documents venv.
Reproduce from the project root:

```
CUDA_VISIBLE_DEVICES=1 python experiments/ml_replay/replay_backtest.py --tickers GE AAPL --speeds 1.0 0.05
```

Outputs: `results/replay_results.json`, `results/{GE,AAPL}_per_filing_scores.parquet`.

## What "0.05×" means here

The existing backtests pre-compute a signal table and then step through bars. This replay is
event-driven: a filing is scored by the model the first time the strategy sees a bar after its filing date,
and every decision's latency is logged. The model's compute per filing is set by the replay speed:

| speed | 512-token windows the model may read per filing | what it corresponds to |
|---|---|---|
| 1.0 | 1 | exactly what module_01b does today (first 2,048 characters) |
| 0.05 | 20 (= 1/0.05) | 20× more inference per filing; the whole document for 99.6–100 % of 8-Ks |

Score per filing = mean over the windows read of P(positive) − P(negative). The frequency-spike detector,
fills, costs, sizing and the "exit when composite < −0.1" rule are unchanged from module_01a/01b. As a
check, module_01a's keyword scorer pushed through this online path reproduces module_01a's metrics to
1e-9 on both tickers (`online_path_matches_module_01a: true`).

## Results (in-sample 1962/1980–2023, $100k, 0.1 % commission, 0.05 % slippage)

GE (15,606 bars, 336 filings scored):

| run | total return (×) | Sharpe | max DD | trades | exit days from sentiment alone |
|---|---|---|---|---|---|
| buy & hold | 153.7 | 0.288 | −85.5 % | 1 | – |
| 01a keyword (reference) | 215.4 | 0.329 | −57.1 % | 232 | 342 |
| frequency spike only (= module_01b as cached) | 209.7 | 0.327 | −57.1 % | 231 | 0 |
| FinBERT, speed 1.0 (1 window) | 200.8 | 0.323 | −57.1 % | 233 | 20 |
| FinBERT, speed 0.05 (20 windows) | 211.7 | 0.328 | −57.1 % | 231 | 20 |

AAPL (10,853 bars, 208 filings scored):

| run | total return (×) | Sharpe | max DD | trades | exit days from sentiment alone |
|---|---|---|---|---|---|
| buy & hold | 1,840.6 | 0.531 | −81.4 % | 1 | – |
| 01a keyword (reference) | 357.9 | 0.446 | −80.1 % | 197 | 153 |
| frequency spike only (= module_01b as cached) | 341.2 | 0.444 | −80.1 % | 194 | 0 |
| FinBERT, speed 1.0 | 341.2 | 0.444 | −80.1 % | 194 | 0 |
| FinBERT, speed 0.05 | 341.2 | 0.444 | −80.1 % | 194 | 0 |

Does it make a profit? In absolute terms every variant turns $100k into $20–34M over 30–60 years, so yes.
But every variant underperforms buy-and-hold on total return, and the only measurable benefit (GE's
drawdown cut from −85.5 % to −57.1 %) is identical across keyword, zero-sentiment and both FinBERT speeds:
it comes entirely from the filing-frequency spike detector.

## Compute

| | one 512-token window | one filing at speed 1.0 | one filing at speed 0.05 | whole GE backtest, model time |
|---|---|---|---|---|
| RTX 4070 Ti | 9 ms | 7 ms | 20 ms (max 159 ms) | 6.9 s |
| CPU (Ryzen 9 7900X) | 148 ms | ≈150 ms | ≈340 ms (20-filing sample) | ≈2 min (extrapolated) |

The decision budget for a daily-bar strategy is one trading day (23,400 s). At speed 0.05 the model reads
99.6 % (GE) / 100 % (AAPL) of each filing's text. Hardware is four to five orders of magnitude away from
being a constraint, on GPU or CPU.

## Model

Spearman correlation between each per-filing score and the forward 30-bar return (first bar after filing):

| score | GE ρ (p) | AAPL ρ (p) | share of filings scored negative |
|---|---|---|---|
| keyword (01a) | +0.03 (0.61) | −0.21 (0.003) | 25 % / 11 % |
| FinBERT, 1 window | −0.11 (0.04) | +0.01 (0.92) | 77 % / 86 % |
| FinBERT, 20 windows | −0.10 (0.07) | −0.13 (0.07) | 80 % / 92 % |
| module_01b's exact rule (raw first 2,048 chars, top label, neutral → 0) | constant 0 (336/336) | constant 0 (208/208) | 0 % |

- FinBERT reads the SEC legal boilerplate as slightly negative for 77–92 % of filings regardless of content;
  the sign carries no information, and giving it the whole document does not change that (1-window vs
  full-document scores correlate 0.37 on GE, 0.87 on AAPL).
- Where a correlation is statistically detectable it has the wrong sign for the strategy (higher sentiment →
  lower forward return). The keyword score is likewise anti-predictive on AAPL.
- Only 12 of 336 GE filings and 1 of 208 AAPL filings score below the −0.1 exit threshold on their own; the
  trailing-30-day mean almost never does. That is why AAPL is identical at both speeds.
- The fine-tuned 01c models in the Documents repo (trained on the same truncated text) collapsed to a single
  class (eval macro-F1 0.21–0.24), consistent with the above.

## Conclusion

The model is failing, not the computer. The sentiment leg is effectively inert at every speed: FinBERT's
per-filing scores have a standard deviation of about 0.03 against an exit threshold of −0.1, so in every run
the trades are the frequency detector's (GE differs by 20 sentiment-only exit days out of 15,576; AAPL by
none). Twenty times more compute per decision reads the entire filing and
moves the result by a few percent of return with zero change in drawdown, and the scores have no
predictive value in the useful direction at any speed. Two structural reasons, neither fixable with
hardware: (1) `ProsusAI/finbert` was trained on financial news, and 8-K primary documents are mostly legal
boilerplate; (2) the EDGAR fetcher downloads only the primary document, never the EX-99 exhibits where the
substantive text (earnings, guidance, restructuring detail) lives. If the text route is to be tried again,
fetch the exhibits and score the exhibit text; otherwise the frequency detector is the whole signal.

## Independent review

The two scripts were reviewed adversarially by a separate agent that re-ran them and cross-checked every
claim: the online path reproduces module_01a's per-bar signals on all 26,399 post-warm-up bars (sentiment
diff 0.0, zero frequency mismatches; z-score std matches pandas to 1.2e-15), forward returns match an
independent pandas reference exactly, no 2024+ data touches any signal, and GPU vs CPU scores differ by at
most 5.7e-8. Four defects it found (legacy-score emulation used unescaped text, a non-stable re-sort that
permuted tied filing dates in the per-filing parquet, an unbound-variable edge case, a weak equality check)
were fixed and the run above is the post-fix result.

## Follow-up (2026-09-17, pre-registered P-E1 → Finding 82): the EX-99 exhibits

The conclusion above ended with "if the text route is to be tried again, fetch the exhibits". Done:
`fetch_exhibits.py` pulled the EX-99 exhibits for every in-sample filing (GE 193/336, AAPL 112/208 have
one; filings without one score 0) and the same replay was re-run on that text
(`--filings-dir data_exhibits --tag exhibits`; results in `results/replay_results_exhibits.json`).

| run (exhibit text) | GE return (×) | GE max DD | AAPL return (×) | AAPL max DD | ρ vs fwd-30 (GE / AAPL) |
|---|---|---|---|---|---|
| frequency spike only | 209.7 | −57.1 % | 341.2 | −80.1 % | – |
| FinBERT, 1 window | 214.5 | −57.1 % | 227.7 | −80.1 % | +0.02 (p .71) / −0.00 (p .96) |
| FinBERT, 20 windows | 207.7 | −57.1 % | 275.3 | −80.1 % | −0.01 (p .86) / +0.03 (p .64) |

Max drawdown is identical in every run and no score correlates with forward returns. The pre-stated
decision rule (≥ 2 pp GE drawdown improvement AND ρ > 0 at p < 0.05) fails on both counts; H0 retained.
The text was not the missing ingredient either: the frequency detector is the whole signal.
