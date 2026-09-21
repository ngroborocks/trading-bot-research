# Pilot note — scoring-agreement pilot (2026-09-20). Not a Finding.

Capped pilot (hard cap $10, spent **$0.29**) asked before committing budget to a full-corpus rerun:

1. Does scoring the **full filing body** (vs the 8,000-char window Finding 09's Claude scorer saw)
   change the bearish-prediction rate or agreement with forward labels, on the filings where the
   window cut the most body?
2. Does an **independent model family** (OpenRouter: `openai/gpt-4o`, `google/gemini-2.5-pro`)
   reproduce Claude's scores or diverge?

Script: `experiments/pilots/pilot_scoring_agreement.py` (`--estimate` / `--run` / `--report`).
Outputs: `results/pilot_sample.parquet`, `results/pilot_scores.json`. No backtest run, hold-out
untouched (every filing < 2024-01-01), no training code touched, no packages installed.

## Sample (25 filings, in-sample)

- **20 "cut" filings** = largest fraction of the filing body beyond the 8,000-char window, taken
  round-robin over ticker × period (≤2009 / 2010–16 / 2017–23) then topped up by cut fraction.
  Cut fraction: min 0.03, median 0.57, max 1.00; body length median 11,039 chars, max 50,000.
- **5 controls** with cut fraction 0 (3 GE, 2 AAPL) — identical text to what (a) saw, so they
  measure pure re-scoring noise.
- GE 18 / AAPL 7: only 9% of AAPL primary documents exceed the window at all (F83 note), so the
  cut stratum is inherently GE-heavy. Periods: ≤2009 ×9, 2010–16 ×10, 2017–23 ×10 (incl. controls).

## Cost estimate (printed before any call) vs actual

| leg | model | est. input tok | est. USD | actual |
|---|---|---|---|---|
| (b) full body | `claude-sonnet-4-6` (Anthropic direct, same model as F09) | 94,332 | $0.31 | **88,584 in / 1,781 out → $0.29** |
| (c) | `openai/gpt-4o` via OpenRouter | 94,332 | $0.26 | not run |
| (c) | `google/gemini-2.5-pro` via OpenRouter | 94,332 | $0.14 | not run |
| total | | | $0.71 | $0.29 |

Estimator (chars/3.5 + 60 per message) was within 3% of the real token count.

## Results

**Leg (c) is BLOCKED:** `.env` holds only `ANTHROPIC_API_KEY`, `ALPACA_KEY`, `ALPACA_SECRET`.
There is no `OPENROUTER_API_KEY`. The script runs (c) automatically once the key is present
(`--run` skips the cached (b) calls; ~$0.40 for both models on this sample).

**Leg (a) vs (b), 25 filings, same model, same prompt, only the text length differs:**

| scorer | bearish rate (score < −0.1) | neutral | bullish | mean | bearish on cut stratum | bearish on controls |
|---|---|---|---|---|---|---|
| (a) F09 cache, 8,000-char window | 0.24 | 0.40 | 0.36 | +0.05 | 0.30 | 0.00 |
| (b) full body | 0.16 | 0.60 | 0.24 | +0.05 | 0.20 | 0.00 |

- 3-class agreement (a) vs (b): **0.68** (17/25); Spearman ρ = +0.73 (p < 0.01);
  **bearish-flag flips: 4 of 25** (3 bearish→not, 1 not→bearish), all in the cut stratum.
- Controls (identical input text, 5 filings): 4/5 identical scores, one +0.20 → +0.10. So
  re-scoring noise alone flips ~1 in 5 classes; the cut-stratum agreement (0.65) is barely
  below that.
- Cut stratum: mean |a − b| = 0.13; correlation between how much text was cut and how much the
  score moved: ρ = +0.13 (none). Seeing the rest of the filing makes Claude **more neutral**
  (neutral 40% → 60%), not more bearish.
- Macro-F1 vs the forward-30-bar label (±5% buckets, n = 25, 5 bearish labels): (a) 0.360,
  (b) 0.359 — identical, and both at the level a 3-class coin would give. Of the 5 filings that
  were actually followed by a >5% drop, (a) flagged 2 bearish and (b) flagged 1 (GE 2008-10-08
  softened from −0.20 to −0.10, just above the threshold); GE 2021-11-05 (a bear-label filing)
  was scored +0.35 by (a) and +0.10 by (b).

## Read-out

- **Question 1 — no.** Giving Claude the whole filing instead of the first 8,000 characters
  changes individual scores about as much as re-running the same text does, lowers the bearish
  rate (0.24 → 0.16) rather than raising it, and leaves label agreement unchanged. Consistent
  with F81–F83: the sentiment leg is inert because 8-K language is not predictive at this
  horizon, not because the models were under-fed.
- **Question 2 — cannot answer yet** (no OpenRouter key). Everything is staged.

## If pursued at scale (needs explicit go-ahead)

Full in-sample corpus = 544 filings (336 GE + 208 AAPL), ~556k input + ~39k output tokens
(scaled from the pilot's measured usage):

| model | est. USD |
|---|---|
| `claude-sonnet-4-6` full body (would replace the F09 cache) | $2.25 |
| `openai/gpt-4o` via OpenRouter | $1.78 |
| `google/gemini-2.5-pro` via OpenRouter | $1.08 |
| all three | **≈ $5.1** |

Recommendation: **do not** re-run the Claude full-body scorer on the corpus — the pilot shows it
would reproduce F09 within re-scoring noise for about $2.25. The only open question with any
information value is the cross-family one (question 2); the cheapest honest test is to add the
OpenRouter key, run the pilot's leg (c) on these same 25 filings (~$0.40), and only then decide
whether a $1–3 corpus run on one other family is worth a Finding. No backtest or hold-out use in
any of this.
