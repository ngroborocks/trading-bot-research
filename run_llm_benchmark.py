"""
run_llm_benchmark.py — W2.2/W2.3: benchmark sentiment scorers on OUR task.

Scores the labeled test set (build_llm_testset.py) with each candidate and measures:
  - agreement: directional accuracy vs the forward-5d-return weak label (sign match)
  - speed: generation tokens/sec (local) / output tok per wall-second (Claude)
  - cost: USD per 1000 docs ($0 local)
  - reliability: % schema-valid JSON
  - cross-model agreement vs Claude (for the tiered low-confidence flag, W3.1)

Resumable + chunkable (the environment kills long background jobs): per-model metrics go to
results/llm_sentiment_benchmark.json and per-doc predictions to results/llm_bench_preds.json,
both merged across invocations. Run a subset per call with --local / --claude-only / --no-claude.

Local models run on the cuda:1-pinned Ollama server (:11435). Gemini is a PRICING-ONLY
column (no GOOGLE_API_KEY in .env).
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from modules.llm.local_client import LocalSentimentClient
from modules.llm.claude_client import ClaudeSentimentClient
from scripts.chunked_run import run_to_completion

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PINNED = "http://127.0.0.1:11435"
LOCAL_MODELS = ["llama3.1:8b", "qwen3:8b", "hermes3:8b", "gemma2:9b"]
CLAUDE_MODEL = "claude-sonnet-4-6"
GEMINI_FLASH_PRICE = {"input": 0.075, "output": 0.30}   # list price USD/1M; NOT run (no key)

OUT = Path("results/llm_sentiment_benchmark.json")
PREDS = Path("results/llm_bench_preds.json")


def _load(p):
    return json.loads(p.read_text()) if p.exists() else {}


def _save(obj, p=OUT):
    p.write_text(json.dumps(obj, indent=2))


def _err_score(e):
    return {"sentiment": 0.0, "confidence": 0.0, "reasoning": "", "_valid_json": False,
            "_latency_s": None, "_tokens_per_s": None, "_input_tokens": 0,
            "_output_tokens": 0, "_cost_usd": 0.0, "_error": str(e)[:80]}


def _score_all_chunked(client, docs, model):
    """Score docs resumably in kill-timer-safe time-bounded chunks (T14, scripts/chunked_run).

    Per-doc scoring is deterministic (temperature 0), so the ordered result is IDENTICAL to a
    single serial pass — this is a checkpointing refactor, not a behaviour change. Chunk state is
    transient (results/llm_bench_chunk_<model>.json) and removed once the model completes.
    """
    safe = model.replace(":", "_").replace("/", "_")
    state = f"results/llm_bench_chunk_{safe}.json"

    def process(d):
        try:
            return client.score(d["text"], ticker=d["ticker"], kind=d["kind"])
        except Exception as e:
            return _err_score(e)

    scores = run_to_completion(docs, process, state, chunk_seconds=150)
    Path(state).unlink(missing_ok=True)
    return scores


def _score_all_parallel(client, docs, workers=5):
    def one(d):
        try:
            return client.score(d["text"], ticker=d["ticker"], kind=d["kind"])
        except Exception as e:
            return _err_score(e)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(one, docs))


def _metrics(scores, labels):
    sent = np.array([s["sentiment"] for s in scores], dtype=float)
    actual_up = np.array([l == "up" for l in labels])
    acc = float(((sent > 0) == actual_up).mean())
    valid = float(np.mean([1.0 if s.get("_valid_json") else 0.0 for s in scores]))
    toks = [s["_tokens_per_s"] for s in scores if s.get("_tokens_per_s")]
    lats = [s["_latency_s"] for s in scores if s.get("_latency_s")]
    return {
        "directional_accuracy": round(acc, 4),
        "valid_json_rate": round(valid, 4),
        "neutral_rate": round(float((np.abs(sent) < 0.05).mean()), 4),
        "median_tokens_per_s": round(float(np.median(toks)), 1) if toks else None,
        "median_latency_s": round(float(np.median(lats)), 3) if lats else None,
        "avg_input_tokens": round(float(np.mean([s.get("_input_tokens", 0) for s in scores])), 1),
        "avg_output_tokens": round(float(np.mean([s.get("_output_tokens", 0) for s in scores])), 1),
        "cost_usd_per_1000_docs": round(float(np.sum([s.get("_cost_usd", 0.0) for s in scores]) / len(scores) * 1000), 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", default=None, help="comma list of local models (default: all)")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--claude-only", action="store_true")
    a = ap.parse_args()

    df = pd.read_parquet("data/llm_benchmark/test_set.parquet")
    docs = df.to_dict("records")
    labels = [d["label_dir"] for d in docs]
    print(f"benchmark on {len(docs)} docs (balanced {labels.count('up')}up/{labels.count('down')}down)\n", flush=True)

    results = _load(OUT)
    results.pop("_agreement_with_claude", None)
    results.pop("gemini-flash (PRICING ONLY, not run)", None)
    preds = _load(PREDS)
    local_models = a.local.split(",") if a.local else LOCAL_MODELS

    if not a.claude_only:
        import requests
        have = set()
        try:
            have = {m["name"] for m in requests.get(f"{PINNED}/api/tags", timeout=10).json().get("models", [])}
        except Exception:
            pass
        for model in local_models:
            key = f"local:{model}"
            if key in results and key in preds:
                print(f"  [resume] {key} already scored", flush=True); continue
            if model not in have:
                print(f"  [skip] {model} not pulled", flush=True); continue
            t0 = time.time()
            scores = _score_all_chunked(LocalSentimentClient(model, host=PINNED), docs, model)
            results[key] = {**_metrics(scores, labels), "elapsed_s": round(time.time() - t0, 1)}
            preds[key] = [float(s["sentiment"]) for s in scores]
            _save(results); _save(preds, PREDS)
            print(f"  done {key} acc={results[key]['directional_accuracy']:.3f} "
                  f"validJSON={results[key]['valid_json_rate']:.2f} "
                  f"{results[key]['median_tokens_per_s']}tok/s {results[key]['elapsed_s']}s", flush=True)

    ckey = f"claude:{CLAUDE_MODEL}"
    if not a.no_claude:
        if ckey in results and ckey in preds:
            print(f"  [resume] {ckey} already scored", flush=True)
        else:
            t0 = time.time()
            cscores = _score_all_parallel(ClaudeSentimentClient(CLAUDE_MODEL), docs, workers=5)
            results[ckey] = {**_metrics(cscores, labels), "elapsed_s": round(time.time() - t0, 1)}
            preds[ckey] = [float(s["sentiment"]) for s in cscores]
            _save(results); _save(preds, PREDS)
            print(f"  done {ckey} acc={results[ckey]['directional_accuracy']:.3f} "
                  f"validJSON={results[ckey]['valid_json_rate']:.2f} "
                  f"${results[ckey]['cost_usd_per_1000_docs']}/1k", flush=True)

    # finalize: gemini projection + cross-model agreement (from persisted preds) + table
    if ckey in results:
        cm = results[ckey]
        gem = (cm["avg_input_tokens"] / 1e6 * GEMINI_FLASH_PRICE["input"]
               + cm["avg_output_tokens"] / 1e6 * GEMINI_FLASH_PRICE["output"]) * 1000
        results["gemini-flash (PRICING ONLY, not run)"] = {
            "directional_accuracy": None, "valid_json_rate": None,
            "cost_usd_per_1000_docs": round(gem, 4),
            "note": "GOOGLE_API_KEY absent from .env; projected from Claude token counts at list price."}
    agree = {}
    if ckey in preds:
        cref = np.sign(np.array(preds[ckey]))
        for k, v in preds.items():
            if k.startswith("local:") and len(v) == len(cref):
                agree[k] = round(float((np.sign(np.array(v)) == cref).mean()), 4)
    results["_agreement_with_claude"] = agree
    _save(results)

    print("\n=== LLM sentiment benchmark ===", flush=True)
    hdr = f"{'model':36s} {'acc':>6s} {'JSON%':>6s} {'tok/s':>7s} {'lat_s':>6s} {'$/1k':>9s}"
    print(hdr); print("-" * len(hdr))
    for k, m in results.items():
        if k.startswith("_") or "PRICING" in k:
            continue
        print(f"{k:36s} {m['directional_accuracy']:>6.3f} {m['valid_json_rate']*100:>5.0f}% "
              f"{str(m['median_tokens_per_s']):>7s} {str(m['median_latency_s']):>6s} {m['cost_usd_per_1000_docs']:>9.4f}")
    if "gemini-flash (PRICING ONLY, not run)" in results:
        g = results["gemini-flash (PRICING ONLY, not run)"]
        print(f"{'gemini-flash (pricing only, not run)':36s} {'   -':>6s} {'   -':>6s} {'      -':>7s} {'     -':>6s} {g['cost_usd_per_1000_docs']:>9.4f}")
    print("\nagreement w/ Claude (sign):", agree, flush=True)
    print("saved -> results/llm_sentiment_benchmark.json", flush=True)


if __name__ == "__main__":
    main()
