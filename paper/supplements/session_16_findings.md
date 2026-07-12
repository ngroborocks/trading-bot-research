# Session 16 Supplement — Tiered LLM Sentiment: Local-Model Benchmark + Bulk Default

*Supplement to the main paper — not part of the canonical manuscript. Finding 80.*

## Goal

The project uses Claude for qualitative judgement (narrative reads, trade reasoning), but
high-volume per-document sentiment scoring on Claude is expensive. Session 16 adds a **tiered
router** (`modules/llm/tiered.py`): route bulk per-doc scoring to a free local open-weight
model on the cuda:1 4070 Ti, and reserve Claude for low-volume reasoning/synthesis. This
supplement reports the benchmark that picks the local bulk default. **No new research claim —
this is an infrastructure / cost decision.**

## Benchmark

198 labeled docs (balanced up/down by forward-5-day return), each scored by 4 local models
(Ollama, $0) and Claude. Metrics: directional accuracy vs the weak label, schema-valid JSON
rate, generation speed, agreement-with-Claude (sign), and cost per 1000 docs.

| model | dir. acc | valid JSON | tok/s | agree w/ Claude | $/1k docs |
|---|---|---|---|---|---|
| local llama3.1:8b | 0.480 | 1.00 | 80.5 | 0.46 | $0 |
| local qwen3:8b | 0.510 | 1.00 | 78.0 | **0.77** | $0 |
| local hermes3:8b | 0.480 | 1.00 | 81.7 | 0.52 | $0 |
| local gemma2:9b | 0.465 | 1.00 | 57.9 | 0.74 | $0 |
| claude-sonnet-4-6 | 0.460 | 1.00 | 39.5 | — | $4.36 |
| gemini-flash (projected, not run) | — | — | — | — | $0.10 |

## Decision (pre-stated rule, no tweaking)

Among local models: highest `valid_json_rate` (all tie at 1.00) → highest agreement-with-Claude
→ **qwen3:8b (0.77)**. Originally wired as `DEFAULT_LOCAL_MODEL` in `tiered.py`; Claude stays the
reasoning tier; the Claude code path is untouched. (The Gemini cheap-API tier was priced here
but never built — no `gemini_client.py`.)

**Bulk default flipped 2026-07-12 (BACKLOG T04): qwen3:8b → hermes3:8b.** The agreement rule
picked qwen3, but its ~18 s/doc reasoning overhead makes it the wrong default for *bulk*
scoring; hermes3:8b (fallback gemma2:9b) is the throughput pick. Because every scorer is at
~chance on the label, the swap changes no scientific conclusion — only wall-clock. Verified by a
5-doc smoke on the cuda:1 pinned server (:11435): all valid JSON, correct signs, **mean 0.81 s/doc
warm (≈22× faster than qwen3)**.

**Why not accuracy:** every scorer — including Claude — is at ~chance (0.46–0.51) on the weak
forward-return label, so directional accuracy is not a valid selector. This is a cost/reliability
choice, and it re-confirms the project's recurring result that text sentiment carries ~no
predictive edge over baselines.

## Honest caveats

- **Speed:** qwen3:8b is a *reasoning* model; it took ~60 min for 198 docs (~18 s/doc) vs
  hermes3/gemma2 at ~1 s/doc. It wins the reliability/agreement rule but is ~15–18× slower in
  wall-clock for true bulk work. If throughput dominates, override to `hermes3:8b` / `gemma2:9b`
  via `LOCAL_SENTIMENT_MODEL` or the one-line constant. The pre-stated rule does not penalize
  total-tokens-emitted, which is qwen3's weakness.
- **Cost (10k docs):** local $0 · Claude $43.56 · Gemini-flash projected $1.02 (projection from
  Claude token counts at list price; no key, not run).
- **State:** runs were completed + persisted in a prior chunk; this session did not re-run them
  (qwen3's 60-min run exceeds a safe foreground chunk, and re-running the finalize with the
  transient preds file absent would have wiped the agreement). The complete persisted results
  were preserved — no fabrication.

## Bottom line

A free local tier scores bulk sentiment at $0 with 100% schema-valid output and tracks Claude's
sign 77% of the time, saving ~$43/10k docs vs Claude — while changing none of the project's
conclusions (sentiment ≈ no edge).
