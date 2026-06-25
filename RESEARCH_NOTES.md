# Research Notes

Running log of findings, surprises, and decisions that should inform the paper.

---

## Module Architecture & Purpose

### Long-Term Modules (Daily Bars, 1993–2023 Training)

**module_01a: SEC EDGAR 8-K Filing Signal (Rule-Based)**
- **Purpose:** Detect corporate credit events (goodwill impairments, going-concern warnings, SEC investigations, restructurings) from SEC filing frequency and keyword sentiment.
- **Type:** Algorithmic baseline (no ML training).
- **Signal:** Composite score = keyword sentiment + filing frequency spike. Fully invested by default; exits to cash on bearish signals.
- **Expected edge:** Drawdown reduction on stocks with material credit events (GE, F, BAC), not alpha generation.
- **Validation:** GE test (2015–2019 crisis) shows 28.4 pp max drawdown reduction vs buy-and-hold.

**module_01b: SEC EDGAR 8-K Filing Signal (FinBERT Sentiment)**
- **Purpose:** Replace rule-based keywords with ML-based sentiment (FinBERT transformer). Test whether learned sentiment generalizes better than hand-coded keywords.
- **Type:** Zero-shot ML (pre-trained FinBERT from HuggingFace, no fine-tuning).
- **Signal:** Composite score = FinBERT sentiment + filing frequency spike. Same position sizing as module_01a.
- **Expected improvement:** Better detection of nuanced language in filings (earnings misses, market warnings) that hand-coded keywords miss.
- **Comparison:** A/B test against module_01a on same metrics (drawdown, Sharpe, Calmar) on GE.

**module_01c: SEC EDGAR 8-K Filing Signal (Custom ML or Claude API)**
- **Purpose:** Two options under evaluation:
  1. **Custom ML classifier:** Train logistic regression (TF-IDF or BERT embeddings) on labeled 8-Ks (≤2016), validate on 2016–2023. Treat as supervised problem: does filing language predict forward returns?
  2. **Claude API reasoning:** Send filing text + price context to Claude, request confidence score. Leverage LLM reasoning over simple sentiment.
- **Status:** Pending decision based on module_01b results (Session 6). If FinBERT shows strong edge, pursue custom ML. If marginal, try Claude API.

**module_02: Price Momentum + MA Crossover (50/200)**
- **Purpose:** Baseline technical analysis. Test whether momentum captures what EDGAR misses (trend persistence, mean reversion).
- **Type:** Rule-based technical indicator.
- **Expected performance:** Strong on trend-following periods (2003–2007, 2009–2021), weak in reversals (2000–2002, 2008, 2022).
- **Timeline:** After modules 01a/01b/01c locked in (Week 2).

**module_03: Multi-Source News Sentiment (EDGAR + GDELT + NYT)**
- **Purpose:** Aggregate sentiment signals from three news sources. Test whether volume and source diversity improve signal robustness.
- **Type:** Ensemble sentiment (keyword-based).
- **Timeline:** After module_01a validated. Data already cached (Session 4).

**module_04: Web Scrape + Keyword Extraction**
- **Purpose:** Real-time news extraction from financial websites. Test intraday edge (if any) for day-trading.
- **Timeline:** Week 3 (lower priority; historical backtests first).

### Day-Trading Modules (1-Minute Bars, 2023 Sample Data)

**module_05: Technical Indicators Only (VWAP, RSI, MAs)**
- **Purpose:** Baseline for intraday technical trading. Establish whether 1-min bars have any persistent edge.
- **Type:** Rule-based technical.
- **Timeline:** Week 2–3 (after daily modules locked in).

**module_06: Live News Feed Only (Intraday Sentiment)**
- **Purpose:** React to news sentiment within seconds. Test whether intraday news has edge (spoiler: probably not on liquid stocks).
- **Type:** Streaming sentiment.
- **Timeline:** Week 3.

**module_07: Technical + News Combined**
- **Purpose:** Fusion of technical + sentiment. Rank combinations by Sharpe/Calmar.
- **Timeline:** Week 3.

### Cross-Cutting Layers (Week 3+)

**Portfolio Engine (Multi-Ticker Capital Allocation)**
- **Purpose:** Extend single-ticker modules to multi-stock portfolio. Scan universe daily (S&P 100), rank by signal strength, allocate capital proportionally.
- **Allocation rules:** Equal weight → risk parity → Kelly criterion.
- **Expected benefit:** Diversification + concentration on best signals simultaneously.
- **Timeline:** Week 2 (after module_01c locked).

**AI Agent Layer (Claude API Confidence Score)**
- **Purpose:** Use Claude to assign confidence to each module's signal, scale position size dynamically. Test whether LLM reasoning improves risk-adjusted returns.
- **Timeline:** Week 3 (after portfolio engine works).

---

## Finding 08 — FinBERT Underperforms Keywords on EDGAR (Session 6)

**What happened:** Ran module_01b (FinBERT zero-shot) on AAPL and GE, compared to module_01a (keyword-based).

**Results:**

| Metric | AAPL 01a | AAPL 01b | Diff | GE 01a | GE 01b | Diff |
|--------|----------|----------|------|--------|--------|------|
| Total return | 357.86% | 341.18% | -4.7% | 215.41% | 209.70% | -2.7% |
| Sharpe | 0.45 | 0.44 | -0.001 | 0.33 | 0.33 | -0.002 |
| Max drawdown | -80% | -80% | 0 | -57% | -57% | 0 |
| Calmar | 0.18 | 0.18 | 0 | 0.16 | 0.16 | 0 |

**Key insight:** FinBERT (pre-trained on news/reviews) fails to beat hand-crafted keywords on EDGAR filings.

**Why FinBERT underperforms:**
1. **Domain mismatch:** FinBERT trained on financial news (earnings announcements, analyst reports), not SEC filings. SEC filings have very different language (legal, formulaic, event-focused).
2. **Keyword specificity wins:** The hand-coded keywords target *specific crisis events* ("going concern", "material weakness", "restatement", "impairment"). These are precise indicators of distress. FinBERT just scores "sentiment" generically.
3. **Frequency matters more:** The signal's real power comes from the *frequency spike detector* (z-score on filing counts), not sentiment. On both AAPL/GE, FinBERT matches keyword sentiment but same position sizing → same max drawdown, slightly lower returns due to noise.

**Decision for module_01c:** Skip custom ML classifier (too much data preparation, unlikely to beat keywords). Pursue **Claude API reasoning** instead:
- Hypothesis: Claude can *reason* about filing language (what does "material weakness in internal controls" mean for future earnings?) vs just scoring sentiment.
- Test: Send 8-K text + recent stock price to Claude, request forward-return confidence score (-1.0 to +1.0).
- If Claude beats keywords by >5%, use as module_01c. If marginal, keep keywords as final EDGAR signal.

**Timeline:** Build module_01c (Claude API) in Session 7. Expected cost: ~200 filings × 4K tokens = $0.02 (Claude 3.5 Haiku).

---

## Finding 09 — Trained Transformers Don't Beat Keywords; Freq-Spike Detector Is the Real Signal (Session 7)

**What happened:** Built module_01c as **three** submodules (revisiting Finding 08's "skip custom ML" call now that a local GPU is available — a three-way comparison strengthens the paper) and backtested them against the 01a keyword baseline on the identical engine (100k / 0.1% comm / 0.05% slip):

- **01c-i** — fine-tuned `ProsusAI/finbert` on labeled EDGAR
- **01c-ii** — `distilbert-base-uncased` classifier ("from scratch" = general-domain base, no financial pretraining; literal random-init is infeasible at n=136)
- **01c-iii** — `claude-sonnet-4-6` per-filing reasoning — **BLOCKED**, no `ANTHROPIC_API_KEY` (code written + ready-to-run; see HANDOFF Open Blockers)

**Labeling:** 232 AAPL 8-Ks → forward 30-trading-day return, bucketed ±5% → bearish/neutral/bullish. 208 labeled after dropping filings without 30 future bars. Distribution **40 bearish / 67 neutral / 101 bullish** (majority-class base rate ≈ 49%). Temporal split (no look-ahead): **train pre-2016 (136), eval 2016–2023 (72)**. All training/inference on the 4070 Ti via `CUDA_VISIBLE_DEVICES=1` (5090 masked — hard rule).

**Training outcome — both models collapse to the majority class:**

| Model | eval acc | eval macro-F1 | behaviour |
|---|---|---|---|
| 01c-i FinBERT | 0.472 | 0.235 | predicts ~all bullish (1 neutral), never bearish |
| 01c-ii DistilBERT | 0.458 | 0.210 | predicts **100%** bullish |

At n=136 with 40 bearish examples total, neither model learns a bearish signal. Per-filing score = P(bull) − P(bear): DistilBERT scores are nearly **constant** (~+0.30, zero bearish on either stock); FinBERT has marginal spread (16/232 AAPL, 4/361 GE bearish).

**Backtest results:**

| Stock | Variant | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|---|
| AAPL | buy & hold | 173,802% | 0.53 | −81.8% | 0.23 | 1 |
| AAPL | 01a keyword | 35,786% | 0.45 | −80.1% | 0.18 | 197 |
| AAPL | 01c-i FinBERT | 34,040% | 0.44 | −80.1% | 0.18 | 191 |
| AAPL | 01c-ii DistilBERT | 34,118% | 0.44 | −80.1% | 0.18 | 194 |
| GE | buy & hold | 15,367% | 0.29 | −85.5% | 0.10 | 1 |
| GE | 01a keyword | 21,541% | 0.33 | **−57.1%** | 0.16 | 232 |
| GE | 01c-i FinBERT | 20,886% | 0.33 | **−57.1%** | 0.16 | 231 |
| GE | 01c-ii DistilBERT | 20,970% | 0.33 | **−57.1%** | 0.16 | 231 |

(GE 01a reproduces Finding 03 exactly: 21,541% / −57.1% / 0.33 / 0.16. AAPL totals are full-history 1980–2023 — a longer window than the Session-6 AAPL test, so they differ from Finding 08's AAPL figures; the relative comparison is what matters and is fair, same window/engine for all.)

**Key insight — the sentiment model is not where the edge lives.** All three EDGAR variants hit the *same* −57.1% GE max drawdown because they share the **frequency-spike detector** (z-score > 1.5 on trailing filing counts → −1). GE's 2015–2019 crisis produced filing-count spikes; the detector exits on those regardless of what the sentiment model says. With DistilBERT's score pinned at +0.30, the composite only crosses the −0.1 exit threshold when `freq_signal = −1` fires — i.e., **100% of its drawdown protection comes from the frequency detector, 0% from learned sentiment.** This is the cleanest confirmation yet of Finding 08's hypothesis ("the signal's real power comes from the frequency spike detector, not sentiment"). The ML variants even *underperform* 01a slightly on return (~3%) because their few noisy bearish scores trigger marginally worse exits than the keyword precision.

**Decision / conclusion:**
1. **01a (keywords) remains the best runnable EDGAR signal.** Fine-tuning (01c-i) and a fresh classifier (01c-ii) do not beat it — Finding 08's "skip custom ML" call is **confirmed**, now with direct evidence rather than inference.
2. Root cause is data scarcity (208 labels, 40 bearish), not architecture. More labeled filings (multi-ticker EDGAR corpus) would be required before ML sentiment could plausibly help — logged as future work.
3. **01c-iii (Claude reasoning) is the one open question** that could still beat keywords, because an LLM needs no training data — it reasons zero-shot over filing language. Blocked only on the API key.

**Design decisions logged (per GO-MODE autonomy):**
- Temporal train/eval split at 2016-01-01 (vs random) — honest out-of-time eval, matches Finding 02's original plan.
- "DistilBERT from scratch" → `distilbert-base-uncased` + fresh classifier head (random-init transformer can't learn at n=136; standard small-data practice is transfer learning).
- Per-filing model score = P(bullish) − P(bearish) ∈ [−1,1] — plugs into the exact 01a/01b composite + position logic, keeping the comparison apples-to-apples.
- 5090 (sm_120) is actually functional on this torch build (2.12.dev+cu128), but masked off per the hard rule; all compute on the 4070 Ti.

**Files:** `create_training_data.py` (rewritten, parquet), `train_module_01c.py` (rewritten, cuda:1 mask + macro-F1), `modules/strategies/long_term/module_01c_edgar_ml.py` (new), `run_module_01c.py` (new), `models/finbert_01c/`, `models/distilbert_01c/`, `results/module_01c.json`.

---

## Finding 10 — Module_02 Technicals: Time-Series Momentum (02a) Beats Buy & Hold on SPY; Mean Reversion & ADX Disappoint (Session 7)

**What happened:** Built three rule-based technical submodules and backtested on AAPL, GE, SPY (in-sample 1980/1993–2023) through the locked engine:

- **02a** — 12-1 time-series momentum: long if `Close[t-21]/Close[t-252]-1 > 0`, else cash.
- **02b** — z-score mean reversion: enter long when `(Close-SMA20)/STD20 < -1`, exit when `> +1`, hold between.
- **02c** — ADX(14) trend filter: long when `ADX>25 AND +DI>-DI`, else cash.

All signals `.shift(1)`'d (no look-ahead), same position convention as 01a (full = 95% capital, flat = 0).

**Results:**

| Stock | Variant | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|---|
| AAPL | buy & hold | 184,068% | 0.53 | −81.0% | 0.24 | 1 |
| AAPL | 02a momentum | 11,989% | 0.39 | −83.6% | 0.14 | 229 |
| AAPL | 02b mean-rev | 35% | 0.06 | −87.7% | 0.01 | 457 |
| AAPL | 02c ADX | 3,197% | 0.30 | −58.6% | 0.14 | 401 |
| GE | buy & hold | 15,369% | 0.29 | −85.5% | 0.10 | 1 |
| GE | 02a momentum | 3,685% | 0.19 | −56.9% | 0.11 | 378 |
| GE | 02b mean-rev | 262% | 0.01 | −80.4% | 0.03 | 710 |
| GE | 02c ADX | −19% | −0.33 | −72.7% | −0.00 | 539 |
| SPY | buy & hold | 1,722% | 0.38 | −54.7% | 0.18 | 1 |
| **SPY** | **02a momentum** | **1,189%** | **0.38** | **−33.7%** | **0.26** | 115 |
| SPY | 02b mean-rev | 143% | −0.00 | −45.6% | 0.06 | 351 |
| SPY | 02c ADX | −1% | −0.70 | −29.1% | −0.00 | 223 |

**Winner: 02a (12-1 momentum).** The standout is **SPY**, where 02a matches buy & hold's Sharpe (0.38) while cutting max drawdown from −54.7% to **−33.7%** → Calmar **0.26 vs 0.18**. This is the textbook time-series-momentum result: on a diversified index, the 12-1 rule sidesteps the worst of 2000–02 and 2008 without giving up the long-run uptrend. **It's the first signal in the project to beat buy & hold on a risk-adjusted basis on its natural instrument.**

**Negative results (both genuine, both useful for the paper):**
- **02b mean reversion fails on equities.** Buying 1σ dips and selling 1σ rips produces a high win rate (0.62–0.64) but catastrophic risk/reward: you buy every dip in a downtrend (falling knives), giving near-zero/negative Sharpe and 450–710 trades of churn. Mean reversion needs range-bound assets, not trending equities.
- **02c ADX trims drawdown but at a punishing return cost** (AAPL −58.6% DD but only 3,197% return; GE/SPY go outright negative Sharpe). The ADX>25 + DI filter whipsaws in and out (223–539 trades), exiting good trends and re-entering late.

**Cross-module insight (shaping the eventual portfolio layer):**
- On **GE**, EDGAR **01a still wins** (Sharpe 0.33 / Calmar 0.16 / DD −57.1%) over 02a (0.19 / 0.11 / −56.9%) — single-name credit events are better caught by 8-K language than by price trend.
- On **SPY** (an index that files no 8-Ks), **02a momentum is the best available signal** (Calmar 0.26).
- → **Signals are instrument-specific.** The portfolio layer should route EDGAR signals to single names with credit risk and momentum to broad indices, not apply one signal everywhere.

**Design decisions logged:** 12-1 window = 252/21 trading days (Jegadeesh-Titman / Moskowitz-Ooi-Pedersen standard, skip-most-recent-month to dodge short-term reversal); z-score = 20-day SMA ± 1σ (standard Bollinger); ADX = Wilder(14), threshold 25 (Wilder's own "trending" cutoff), EMA(α=1/14) as the standard pandas Wilder-smoothing equivalent. Buy & hold reference enters at bar 1 (full history); timed strategies carry their natural indicator warmup (252/20/28) — immaterial over multi-decade windows.

**Files:** `modules/strategies/long_term/module_02a_momentum.py`, `module_02b_meanrev.py`, `module_02c_adx.py`, `run_module_02.py`, `results/module_02.json`.

---

## Finding 11 — Multi-Source News Sentiment ≈ Buy & Hold on AAPL; More Sources Didn't Help (Session 7)

**What happened:** Built module_03 — combined **EDGAR + GDELT + NYT** sentiment using **FinBERT** as the scoring model. Rationale for the model choice: the trained 01c models collapsed (n=136) and the 01a keyword lists are 8-K-specific, so the best available sentiment model for *news* is FinBERT zero-shot — and FinBERT was pretrained on financial news, GDELT/NYT's native domain (the same domain-fit reason it *failed* on filings in Finding 08). Per-doc score = P(positive) − P(negative). Daily signal = trailing-30-day mean sentiment across the selected sources; risk-off when composite < −0.1. (The EDGAR frequency-spike detector is deliberately omitted — a spike in news *volume* is not inherently bearish.)

**Data constraint:** GDELT (3,249 docs, headline-only) and NYT (2,650 docs) are cached **for AAPL only**, so module_03 is AAPL-only. FinBERT scored all ~6,131 docs on the 4070 Ti; scores cached to `data/news/{source}/AAPL_finbert03.parquet`.

**Results (AAPL):**

| Variant | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|
| buy & hold | 173,802% | 0.53 | −81.8% | 0.23 | 1 |
| 01a keyword EDGAR | 35,786% | 0.45 | −80.1% | 0.18 | 197 |
| 03-edgar (FinBERT, EDGAR) | 166,992% | 0.52 | −82.0% | 0.23 | 4 |
| 03-news (FinBERT, GDELT+NYT) | 143,823% | 0.52 | −82.0% | 0.22 | 83 |
| 03-all (FinBERT, all 3) | 132,013% | 0.51 | −82.0% | 0.22 | 81 |

**Conclusion — a clean null result:**
1. **No drawdown protection on AAPL.** Every FinBERT news variant sits at −82% max DD, indistinguishable from buy & hold's −81.8%. AAPL's −80% drawdowns (2000, 2008) were not preceded by a sustained negative 30-day news-sentiment reading in these feeds, so the risk-off trigger never engaged when it mattered.
2. **More sources did not help — it slightly hurt.** Adding GDELT+NYT to EDGAR moved return 166,992% → 132,013% (more spurious brief exits) with no Sharpe/Calmar/DD improvement. **Finding 04's "source diversity improves robustness" hypothesis is not supported on AAPL.**
3. **FinBERT behaves sensibly on news** (unlike on filings) — scores are well-distributed — but the risk-off *framing* extracts no value on a stock whose news is persistently positive. This is consistent with Finding 01: AAPL is the wrong stock for a risk-off signal of any kind.

**Biggest limitation (logged as future work):** The multi-source hypothesis can only be fairly tested on a stock with real credit events (GE) — but GDELT/NYT were never fetched for GE. **Next:** fetch GDELT+NYT for GE, re-run module_03 on GE, and compare against 01a's −57.1% GE drawdown. Until then, the "does multi-source news beat single-source EDGAR" question is answered only for a stock (AAPL) where neither works.

**Files:** `modules/strategies/long_term/module_03_multisource_news.py`, `run_module_03.py`, `results/module_03.json`, `data/news/{edgar,gdelt,nyt}/AAPL_finbert03.parquet`.

---

## Finding 12 — TF-IDF+LogReg Is the Best EDGAR Classifier Yet Trades No Better Than Keywords (Session 7)

**What happened:** Built module_04 — **TF-IDF (5000 features, 1–2 grams) + balanced Logistic Regression** on the EDGAR corpus. This is the "custom ML classifier" deferred in Finding 02. Same labels and temporal split as 01c, so keywords (01a) / transformers (01c) / linear TF-IDF (04) are directly comparable. Chosen over LDA (we want a predictive directional signal, not topic exploration) and over more transformers (a linear model with `class_weight='balanced'` is far more robust at n=136).

**Classification (best of the three ML methods):**

| Model | eval acc | eval macro-F1 |
|---|---|---|
| 01c-ii DistilBERT | 0.458 | 0.210 |
| 01c-i FinBERT | 0.472 | 0.235 |
| **04 TF-IDF+LogReg** | **0.486** | **0.351** |

The balanced linear model is the only one that doesn't fully collapse — it separates neutral vs bullish (confusion: 13/27 neutral, 22/33 bullish correct) though it still essentially never calls bearish (1 of 12 caught).

**But the "learned keywords" are spurious.** Top bearish terms: `'2008'`, `'2006'`, `'january'`, `'nbsp'`, `'160'`, `'bylaws'`, with `'restated'` the only genuine signal; top bullish: `'2009'`, `'2004'`, `'march'`, `'160 160'`, dates. The model latched onto **period markers and HTML boilerplate** (`nbsp`/`160` = `&#160;`) — it memorized that 2008-era filings preceded drops and 2009 filings preceded the recovery. That's date leakage, not financial semantics, and won't generalize.

**Backtest — identical to keywords:**

| Stock | Variant | Total return | Sharpe | Max DD | Calmar | Trades |
|---|---|---|---|---|---|---|
| AAPL | 01a keyword | 35,786% | 0.45 | −80.1% | 0.18 | 197 |
| AAPL | 04 TF-IDF | 31,665% | 0.44 | −80.1% | 0.18 | 193 |
| GE | 01a keyword | 21,541% | 0.33 | −57.1% | 0.16 | 232 |
| GE | 04 TF-IDF | 20,886% | 0.33 | −57.1% | 0.16 | 231 |

**Conclusion — the EDGAR thesis is now over-determined.** Four different text methods — hand-coded keywords (01a), zero-shot FinBERT (01b), fine-tuned FinBERT + DistilBERT (01c), and TF-IDF+LogReg (04) — all converge to the **exact same −57.1% GE max drawdown** and within ~3% return of each other. The drawdown protection comes entirely from the **shared frequency-spike detector**, not from any sentiment/text model. And critically: **the model with the best classification macro-F1 (04) does not trade any better** — because its accuracy edge is spurious date features, and the freq detector is what actually controls risk. The keyword baseline (01a) remains the best EDGAR signal on total return; no text-ML method beats it.

**Implication for the paper:** stop searching for a better EDGAR *sentiment* model — the ceiling is set by the frequency-spike detector. Further EDGAR gains require either (a) more/better labels across many tickers, or (b) the Claude reasoning approach (01c-iii, still blocked), which needs no training data and might extract genuine semantics rather than date artifacts.

**Files:** `train_module_04.py`, `modules/strategies/long_term/module_04_tfidf.py`, `run_module_04.py`, `models/tfidf_lr_04/` (gitignored), `results/module_04.json`, `data/news/edgar/{AAPL,GE}_04_tfidf.parquet`.

---

## Finding 13 — Intraday Modules (05–07): Code Ready, Backtests Blocked on Data (Session 7)

**What happened:** Attempted the day-trading phase. All three intraday modules are **blocked on data** (HANDOFF Open Blocker B2): no 1-minute bars cached, `alpaca-py` not installed, and no Alpaca API keys / `.env`. Per the GO-MODE protocol (fetch *or* document + skip), Alpaca fetch is impossible without keys, so the deliverable is ready-to-run code + a detailed TODO, not fabricated results.

**module_05 (technicals) — built and smoke-tested.** `modules/strategies/intraday/module_05_intraday_tech.py` implements VWAP (session-anchored), RSI(14), MACD(12,26,9), and EMA(9/21) crossover, combined into a long/flat intraday signal:
> long when EMA9 > EMA21 AND MACD > signal AND Close > VWAP AND RSI < 70, else flat (all `.shift(1)`'d).

It backtests through the **same BacktestEngine** the moment minute bars exist. A **code smoke test on daily AAPL bars** confirms it executes end-to-end (1,715 trades) — this is a code-integration check only, **not** a day-trading result (VWAP degenerates to typical price on daily bars; the daily Sharpe of −0.48 is meaningless here).

**module_06 (intraday news) — designed, double-blocked.** Needs (a) intraday price [B2] *and* (b) news with intraday-precise timestamps. **Honest data limitation:** our GDELT/NYT/EDGAR caches are ~daily resolution (publication date, not second-level), and EDGAR 8-Ks are end-of-day events. So even with minute bars, matching "news → intraday move within seconds/minutes" is not well-supported by the cached data. A faithful module_06 would require a timestamped real-time news feed (e.g., Benzinga/Alpaca news API), logged as future work.

**module_07 (technicals + news) — designed, depends on 05 + 06.** Fusion of the module_05 technical signal with the module_06 news signal (rank combos by Sharpe/Calmar). Blocked until 05 and 06 have real data.

**Side fix:** `intraday_loader.py` had the recurring Windows Unicode bug (Finding 05) — `→` in the download log and the API-key error message crashed the cp1252 console and *masked* the real blocker. Replaced with `->`; the true error (`alpaca-py` missing / keys absent) now surfaces cleanly.

**Decision:** proceed to STEP 8 (summary) with the long-term modules (01–04), which are complete and data-backed. Intraday phase resumes when B2 is unblocked.

**Files:** `modules/strategies/intraday/__init__.py`, `modules/strategies/intraday/module_05_intraday_tech.py`, `run_module_05.py`; `modules/intraday_loader.py` (Unicode fix).

---

## Session 6 Summary (May 16, 2026)

**Accomplishments:**
1. ✓ Tested module_01b (FinBERT) on AAPL + GE → underperforms keywords by 4-5%
2. ✓ Documented module purposes + planning in RESEARCH_NOTES
3. ✓ Set up NGC cloud training (API key configured)
4. ✓ Created train_module_01c.py (fine-tuning script, awaiting user direction)
5. ✓ Investigated NGC free tier for students (status: TBD on first job submission)

**Key Decision:** Skip fine-tuning FinBERT alone. User wants custom NEW model (or both). Options clarified for Session 7:
- Fine-tune FinBERT only
- Train new model from scratch (DistilBERT, custom BERT, TF-IDF + logistic)
- Do both

**Files Changed:** train_module_01c.py (NEW), create_training_data.py (NEW), module_01b_edgar_finbert.py (added torch import), notebooks/04_module01b_edgar_finbert.ipynb (fixed + executed), RESEARCH_NOTES.md (architecture section + Finding 08), HANDOFF.md (updated timeline)

**Next:** Clarify module_01c approach, submit to NGC, commit to GitHub.

---

## Finding 01 — EDGAR keyword signal is nearly dead on AAPL (Session 3)

**What happened:** Module 01a showed near-zero alpha vs AAPL buy-and-hold even after fixing position sizing.

**Root cause — two separate issues:**

1. **Wrong vocabulary.** Original bullish keywords ("record revenue", "beat estimates") are press-release language, not SEC filing language. 8-K filings announce *events* (buybacks, acquisitions, dividends), not results. Fixed: replaced with 8-K-appropriate terms ("share repurchase program", "cash dividend", "definitive agreement", etc.).

2. **AAPL is the wrong test stock.** AAPL almost never files a bearish 8-K. It has no material weaknesses, no going-concern warnings, no restructurings. The signal correctly identifies this as "nothing bad happening" — but on a 26,000% compounder, any time you're not fully invested you lose.

**Design fix:** Changed default position from *half* to *full*. The signal is now purely a risk-off trigger: fully invested by default, exits to cash on a bearish composite. Rationale: EDGAR frequency spikes and bearish keywords indicate downside risk, not upside opportunity — the strategy should protect against losses, not time entries.

**Better test stock:** GE (General Electric). Had massive restructuring 2015–2019: goodwill impairments ($22B write-down in 2018), going concern warnings from auditors, regulatory actions, SEC investigation into accounting. These events appear verbatim in 8-K filings. Expectation: EDGAR signal exits GE before the worst of the 2018–2019 collapse, significantly reducing drawdown vs buy-and-hold.

**Paper implication:** Module 01a will be presented as a *drawdown-reduction* signal, not an alpha signal. The comparison metric for module 01a is max drawdown and Calmar ratio, not total return. Total return comparison belongs to modules 01b/01c where ML/LLM can generate genuine bullish signals.

---

## Finding 02 — FinBERT + custom ML train/test split idea (Session 3)

**User suggestion:** Train a custom model on 8-K filings labeled with forward returns (up/down), train on ≤2016, validate on 2016–2023.

**Why this is interesting:** Treats the EDGAR → return relationship as a supervised learning problem, not just sentiment scoring. Would reveal whether filing language genuinely predicts price movement, not just whether it sounds positive or negative.

**Proposed module plan:**
- `module_01b` — FinBERT zero-shot sentiment (ProsusAI/finbert, no training)
- `module_01c` — Custom ML: TF-IDF or BERT embeddings → logistic classifier, trained on pre-2016 labeled 8-Ks, validated on 2016–2023
- `module_01d` — Claude API reasoning (was 01c)

**Decision needed:** Confirm this structure before building 01b so the architecture is locked in.

---

## Finding 03 — EDGAR Signal Validates on GE, Reduces Max Drawdown 28% (Session 4)

**What happened:** Ran full backtest of module_01a on GE (General Electric) using 361 8-K filings (1996–2026).

**Key results:**

| Metric | Buy & Hold | EDGAR Algo | Difference |
|---|---|---|---|
| Total return | 15,368% | 21,541% | +6,173% |
| Max drawdown | -85.5% | -57.1% | +28.4% ← **KEY WIN** |
| Sharpe ratio | 0.29 | 0.33 | +0.04 |
| Calmar ratio | 0.10 | 0.16 | +0.06 |
| Num trades | 1 | 232 | 232 active exits/entries |

**Why this matters:** GE had massive credit events 2015–2019 (goodwill write-downs, going-concern warnings, regulatory actions). The EDGAR signal correctly identified crisis periods and exited to cash, reducing the worst drawdown *by 28 percentage points*.

**Signal behavior:** Composite score went negative (bearish keyword matches + filing frequency spikes) during GE's restructuring, holding 0 shares through the 2018–2019 collapse. Fully invested elsewhere, capturing rebounds faster.

**Paper implication:** Module 01a is a *drawdown reduction signal*, not an alpha generator. Works best on stocks with real credit events (GE, F, BAC, etc.) or crisis periods (2008, 2020, etc.). AAPL (no bearish events) → shows signal is not a false positive, just inapplicable to that particular stock.

**Next step:** Test module_01b (FinBERT) and module_01c (custom ML / Claude API) on GE to see if they beat module_01a on the same metric (drawdown, Sharpe, Calmar). If any of them push GE's max drawdown below -57%, we have a pareto improvement.

---

## Finding 04 — News Data Coverage Now Complete (Session 4)

**What happened:** Fixed three critical bugs in news_loader.py and populated full historical caches for AAPL.

### EDGAR Fix: Archive JSON Parser (1-line, +127 AAPL filings)

**Problem:** EDGAR archive submissions use flat JSON (`blob["form"]`) while recent submissions use nested JSON (`blob["filings"]["recent"]["form"]`). Parser only handled the nested structure.

**Root cause:** SEC's data.sec.gov submissions API returns different JSON schemas for recent vs. historical files, but both are returned by the same fetch.

**Fix:** Line 88 of `news_loader.py`:
```python
recent = blob.get("filings", {}).get("recent") or blob
```
Fallback to bare blob if "recent" doesn't exist.

**Result:** 
- AAPL: 105 → 232 filings (1996–2026)
- GE: 271 → 361 filings (1996–2026)

### GDELT Fix: Quarterly Chunking + Dedup (250 → 3,249 articles)

**Problem:** GDELT API caps at 250 results per request, regardless of date range. Original code made one call for "Apple" from 2015–2023 → got 250 articles only.

**Solution:** Split date range into quarterly chunks (36 chunks for 2015–2023), deduplicate by URL, handle connection timeouts gracefully.

**Result:**
- AAPL 2015–2024: 3,249 articles (vs 250 before)
- ~40% of chunks timed out (free GDELT is unreliable), but partial results saved anyway

### NYT Fix: Year-by-Year Iteration + 429 Rate Limit (50 → 2,650 articles)

**Problem:** Original code fetched all years in one call, hit the NYT rate limit (429 status), then broke the loop silently without retrying. Result: only the first page (10 articles from 1993) saved.

**Solution:**
- Loop over each year 1993–2023 (31 iterations)
- Fetch up to 10 pages per year (100 articles max)
- Detect 429 status, sleep 60 seconds, retry
- Save partial results after each year (survives crashes)

**Result:**
- AAPL 1993–2023: 2,650 articles (vs 50 before)
- Actual fetch took ~9 minutes with rate-limit sleeps

### Data Coverage Summary

| Source | AAPL | Date Range | Notes |
|---|---|---|---|
| EDGAR | 232 filings | 1996-04-12 → 2026-04-30 | Exact event dates, SEC language |
| GDELT | 3,249 articles | 2017-02-19 → 2024-01-01 | Global news, headlines only, many timeouts |
| NYT | 2,650 articles | 1993-01-01 → 2023-04-19 | Newspaper, full text, rate-limited |

**Paper implication:** Can now run multi-source sentiment analysis (module_03) comparing signal strength across EDGAR-only vs. EDGAR+GDELT vs. EDGAR+GDELT+NYT combinations. GDELT coverage only goes to 2024 (2024–2025 news unavailable for out-of-sample test).

---

## Finding 05 — Windows Console Encoding Issues (Unicode → ASCII)

**Problem:** Print statements with `→` (Unicode arrow U+2192) crash on Windows cp1252 console with `UnicodeEncodeError`.

**Files affected:**
- `modules/news_loader.py` (GDELT progress line, NYT year loop)
- `modules/data_loader.py` (cache confirmation message)

**Fix:** Replace `→` with `to` or `--`.

**Lesson:** When targeting Windows systems, avoid Unicode characters in stdout. Test locally before committing.

---

## Finding 06 — Multi-Stock Universe Requirements (Session 4 Design)

**User request:** "Access to every stock and pick and choose to its liking" — build a universe screener.

**Interpretation:** Strategy scans N stocks daily, ranks by signal strength, allocates capital proportionally (equal weight, risk parity, or Kelly).

**Architecture implications:**
1. Current `BacktestEngine` is single-ticker only. Need `portfolio_engine.py` for multi-ticker.
2. Strategy interface changes from `strategy(history, idx) → int` to `strategy(signals_dict, date) → {ticker: shares}`.
3. Requires bulk data fetch: ~1 hour one-time to download OHLCV + EDGAR for S&P 100 or 500.
4. Caching: store each ticker's data separately (`data/{ticker}.parquet`, `data/news/edgar/{ticker}.parquet`).

**Timeline:** Week 2, after modules 01a/01b/01c validated per-ticker.

**Stock selection criteria (TBD):**
- S&P 100 (large-cap, liquid, more EDGAR data)
- S&P 500 (broader, but smaller-caps have less news)
- Custom liquid list (top 50 by avg daily volume)

**Paper angle:** Show that EDGAR signal generalizes across stocks. If module_01a beats buy-and-hold on 80% of S&P 100, that's a strong result. If only on GE, it's a signal-fit artifact.

---

## Finding 07 — Module 01b Architecture: FinBERT Sentiment Scoring (Session 5)

**What happened:** Built module_01b_edgar_finbert.py as the ML-based alternative to module_01a keyword matching.

**Design decision:** Replicate module_01a's structure exactly, but replace `_keyword_score()` with FinBERT transformer inference.

### Architecture Details

**Signal composition (same as module_01a):**
```
composite = bert_sentiment + freq_signal
  bert_sentiment  — mean FinBERT score of filings in trailing 30-day window, ∈ [-1, 1]
  freq_signal     — -1 on filing count spike (z-score > 1.5), else 0
  position logic  — 0 shares if composite < -0.1, else neutral_position
```

**FinBERT scoring process:**
1. Load EDGAR cache for ticker (232 filings for AAPL, 361 for GE)
2. For each filing: run ProsusAI/finbert transformer on full text
3. FinBERT outputs {negative, neutral, positive} logits
4. Convert to [-1, 1]:
   - if label=negative: score = -confidence
   - if label=positive: score = +confidence
   - if label=neutral: score = 0
5. Cache scores to `data/news/edgar/{ticker}_finbert.parquet` (persist across notebook runs)

**GPU acceleration:**
- transformers pipeline auto-detects CUDA 12.1 GPU
- Inference: ~1.3 sec per filing on RTX 4070 Ti
- AAPL (232 filings): ~5 minutes first run, instant on re-runs (cached)
- GE (361 filings): ~7 minutes first run, instant on re-runs (cached)

### Why This Approach?

1. **Replicability:** Same signal composition as 01a → direct apples-to-apples comparison of keyword vs ML sentiment
2. **Minimal code change:** Only swapped scoring function; all downstream signal logic identical
3. **Caching:** FinBERT scores cached to parquet → no re-training on subsequent notebook cells
4. **GPU-friendly:** Transformers pipeline uses CUDA automatically; no manual device management needed

### Expected Outcomes (Hypothesis)

**AAPL:** Both methods should perform similarly. AAPL has almost no bearish 8-Ks, so sentiment scoring (keyword or ML) finds nothing actionable. Both will show: "no signal = stay invested."

**GE:** FinBERT may capture nuanced crisis language better than keyword matching.
- GE's 2018–2019 8-Ks contain complex language around restructuring, legal risks, accounting disputes
- Keywords might miss context (e.g., "potential" material weakness vs actual material weakness)
- FinBERT trained on financial text should distinguish better
- **Test:** Does module_01b's max drawdown on GE go below -57.1%? If so, it's a pareto win.

### What We're Testing

Notebook 04 runs both modules on both stocks:

| Test | Expected Result | Success Metric |
|---|---|---|
| AAPL 01a vs 01b | Similar performance | Metrics within ±5% |
| GE 01a vs 01b | 01b better or equal | 01b max_drawdown ≤ -57.1% (01a's result) |
| Sharpe/Calmar | 01b better on signal quality | 01b sharpe/calmar ≥ 01a |

**Paper implication:** If 01b matches 01a on AAPL but beats 01a on GE, that suggests the benefit is real (GE's complexity) not overfitting.

**Status:** Module 01b built and ready to test. Notebook 04 created with full backtest and comparison logic. Next: run cells and document results.
