"""
local_client.py — local open-weight sentiment scoring via Ollama (W1.2).

Drop-in peer of ClaudeSentimentClient with an identical .score() contract, but $0 /
runs on the local GPU. Uses Ollama's structured-output `format` (a JSON Schema) so even
small models emit schema-valid JSON via constrained decoding rather than prompt-and-pray.

GPU note (HARD RULE: cuda:1 / 4070 Ti): Ollama picks the GPU from the SERVER process env,
not the client. To pin inference to the 4070 Ti, run a server with Vulkan off + CUDA masked:

    CUDA_VISIBLE_DEVICES=1 OLLAMA_VULKAN=0 OLLAMA_HOST=127.0.0.1:11435 ollama serve

then point this client at it (host="http://127.0.0.1:11435" or env OLLAMA_HOST). Disabling
Vulkan matters: Ollama 0.30 enumerates the 5090 via Vulkan even when CUDA_VISIBLE_DEVICES
hides it from CUDA, so Vulkan-on would still schedule onto the 5090.
"""
import json
import os
import time

import requests

from modules.llm import SENTIMENT_SCHEMA, SYSTEM, build_user, coerce

DEFAULT_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")


class LocalSentimentClient:
    def __init__(self, model="llama3.1:8b", host=None, num_ctx=4096, timeout=180):
        self.model = model
        self.host = (host or DEFAULT_HOST).rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.num_ctx = num_ctx
        self.timeout = timeout

    def score(self, text, ticker="", kind="Text"):
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": build_user(text, ticker, kind)},
            ],
            "stream": False,
            "format": SENTIMENT_SCHEMA,                 # constrained JSON output
            "options": {"num_ctx": self.num_ctx, "temperature": 0.0},
        }
        t0 = time.time()
        r = requests.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
        latency = time.time() - t0
        r.raise_for_status()
        d = r.json()
        content = d.get("message", {}).get("content", "")
        valid = True
        try:
            raw = json.loads(content)
        except (json.JSONDecodeError, TypeError):
            valid = False
            raw = {}
        out = coerce(raw)
        eval_count = d.get("eval_count") or 0
        eval_ns = d.get("eval_duration") or 0
        out.update({
            "_model": self.model,
            "_valid_json": valid,
            "_latency_s": round(latency, 3),
            "_output_tokens": eval_count,
            "_input_tokens": d.get("prompt_eval_count") or 0,
            "_tokens_per_s": round(eval_count / (eval_ns / 1e9), 1) if eval_ns else None,
            "_cost_usd": 0.0,                           # local inference is free
        })
        return out


def score_sentiment(text, model="llama3.1:8b", host=None, ticker="", kind="Text"):
    return LocalSentimentClient(model, host).score(text, ticker, kind)
