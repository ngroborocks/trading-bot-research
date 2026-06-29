# modules/llm — unified LLM sentiment clients (Session 16)

Tiered sentiment scoring: route bulk grunt work to a **local** open-weight model (free,
on the 4070 Ti) and reserve **Claude** for reasoning-heavy synthesis. Every backend exposes
the same `.score(text, ticker, kind) -> dict` contract (schema in `modules/llm/__init__.py`),
so they are drop-in swappable.

```python
from modules.llm.local_client import LocalSentimentClient   # Ollama, $0
from modules.llm.claude_client import ClaudeSentimentClient  # claude-sonnet-4-6

out = LocalSentimentClient("llama3.1:8b", host="http://127.0.0.1:11435").score(
    "Apple cuts full-year guidance on weak iPhone demand", ticker="AAPL", kind="Headline")
# {sentiment: -1.0, confidence: 0.9, reasoning: "...",
#  _model, _valid_json, _latency_s, _tokens_per_s, _input_tokens, _output_tokens, _cost_usd}
```

## Candidate models (W1.1) — fit on the RTX 4070 Ti (12 GB, ~8.9 GB free)

All inference is pinned to **cuda:1 / 4070 Ti** per the project hard rule (see GPU pinning
below). At `num_ctx=4096` an 8B model loads in ~5.2 GB, so one model fits at a time.

| Model (Ollama tag) | Size | Fits 4070 Ti? | Notes |
|---|---|---|---|
| `llama3.1:8b` | 4.9 GB | ✅ | Requested baseline. |
| `qwen3:8b` | 5.2 GB | ✅ | Strong structured output (supersedes the requested qwen2.5:7b). |
| `hermes3:8b` | 4.7 GB | ✅ | Llama-3 finetune, good instruction following. |
| `gemma2:9b` | 5.4 GB | ✅ | The plan's GLM fallback (GLM-4 not in the Ollama library; pulled this session). |
| `phi4:14b` | 9.1 GB | ⚠ borderline | Exceeds free VRAM at 4096 ctx → partial CPU offload (slow); benchmarked only if it fits. |
| `llama3.3:70b` | ~40 GB | ❌ | Far exceeds 12 GB — skipped per plan. |
| `gemma4:26b`, `qwen3:14b/32b`, `mistral-small3.2:24b` | 9–28 GB | ❌ | Exceed the 4070 Ti; would need the 5090 (masked per rule). |

## Clean JSON output (W1.3)

Ollama applies **each model's own chat template automatically** through `/api/chat` (you pass
`messages=[{role,content}]`, never raw template tokens). Template families: Llama-3.x uses
`<|start_header_id|>…<|eot_id|>`, Qwen3/Hermes use ChatML (`<|im_start|>…<|im_end|>`), Gemma2
uses `<start_of_turn>…<end_of_turn>`. You do **not** hand-write these.

To force schema-valid JSON we pass Ollama's **structured-output `format`** (a JSON Schema) on
the request — this constrains decoding so even small models emit valid JSON instead of
prose+parse. Combined with `temperature=0` for determinism:

```python
payload = {"model": model, "messages": [...], "stream": False,
           "format": SENTIMENT_SCHEMA,            # constrained decoding -> valid JSON
           "options": {"num_ctx": 4096, "temperature": 0.0}}
requests.post(f"{host}/api/chat", json=payload)
```

`local_client.py` still defends with `coerce()` (clamps `sentiment` to [-1,1], `confidence`
to [0,1]) because small models occasionally emit out-of-range numbers even under constraint.

Claude uses **forced tool-use** (`tool_choice={"type":"tool","name":"record_sentiment"}`) for
guaranteed structured output — more robust across SDK versions than the `output_config`
json_schema path (which S13 flagged unverified here).

## GPU pinning to cuda:1 (4070 Ti)

Ollama selects the GPU from the **server** process env, not the client. The default desktop
server schedules onto the 5090 (most free VRAM) and, on 0.30, enumerates the 5090 via **Vulkan**
even when `CUDA_VISIBLE_DEVICES` hides it from CUDA. To pin to the 4070 Ti, run a dedicated
server with Vulkan off + CUDA masked, and point the client at it:

```bash
CUDA_VISIBLE_DEVICES=1 OLLAMA_VULKAN=0 OLLAMA_HOST=127.0.0.1:11435 ollama serve
```

This leaves the main server (and Jarvis) on the 5090 untouched. The clients default to
`OLLAMA_HOST` env or `http://127.0.0.1:11434`; pass `host="http://127.0.0.1:11435"` for the
pinned server.

## Pricing reference (authoritative, USD per 1M tokens)

| Model | Input | Output |
|---|---|---|
| claude-sonnet-4-6 | $3.00 | $15.00 |
| claude-opus-4-8 | $5.00 | $25.00 |
| claude-haiku-4-5 | $1.00 | $5.00 |
| **local (Ollama)** | **$0** | **$0** |

(Gemini Flash list price ~$0.075 in / $0.30 out per 1M is cited in the benchmark for the cost
comparison but was **not run** this session — `GOOGLE_API_KEY` is absent from `.env`.)
