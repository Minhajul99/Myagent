# Local Agent — Plan

A fully offline AI agent running on this PC (RTX 5070 Ti Laptop, 12 GB VRAM, Windows 11, Python 3.14).
The model runs in Ollama; a Python loop gives it tools (files, shell) and asks before anything risky.

**Design goal:** swapping or adding a model is a config change, not a code change.

---

## 1. Target folder layout

```
Local Agent/
├── plan.md                 ← this file
├── README.md               ← how to install and run
├── requirements.txt        ← ollama, pyyaml
├── models.yaml             ← model registry (the only place models are named)
├── Modelfiles/             ← Modelfiles for local / custom GGUF models
├── agent/
│   ├── main.py             ← CLI entry: chat loop, --model flag
│   ├── loop.py             ← agent loop (model ↔ tools), MAX_STEPS guard
│   ├── config.py           ← loads models.yaml, picks the active model
│   ├── backends/
│   │   ├── base.py         ← Backend interface: chat(messages, tools) -> reply
│   │   ├── ollama_backend.py
│   │   └── openai_backend.py ← LM Studio, llama.cpp server, vLLM (Lesson 13)
│   └── tools/
│       ├── __init__.py     ← tool registry
│       ├── files.py        ← list_dir, read_file, write_file
│       └── shell.py        ← run_command (always asks first)
└── tests/
    └── tool_call_check.py  ← one-shot test: does a model call tools correctly?
```

The starter script (`D:\Education\1. MUN\Complex Networking\local-agent\agent.py`) gets split into `loop.py`, `tools/` and `backends/ollama_backend.py`.

---

## 2. Model integration design (the extension point)

### 2.1 Model registry — `models.yaml`

Every model is one entry. The agent code never hard-codes a model name.

```yaml
default: qwen3-8b

models:
  qwen3-8b:
    backend: ollama
    name: qwen3:8b              # what `ollama pull` / `ollama list` uses
    source: ollama-library
    tools: true                 # verified with tests/tool_call_check.py
    context: 8192               # num_ctx passed to Ollama
    options: { temperature: 0.3 }
    notes: "Default. ~5 GB VRAM. Thinking mode on by default."

  qwen3-14b:
    backend: ollama
    name: qwen3:14b
    source: ollama-library
    tools: true
    context: 4096               # less VRAM headroom
    notes: "Smarter, ~9 GB VRAM."

  # --- Hugging Face GGUF example (pull directly) ---
  # gemma3-12b:
  #   backend: ollama
  #   name: hf.co/unsloth/gemma-3-12b-it-GGUF:Q4_K_M
  #   source: huggingface
  #   tools: unknown            # run tool_call_check.py before trusting it
  #   context: 4096

  # --- Local GGUF file example (via Modelfile) ---
  # my-model:
  #   backend: ollama
  #   name: my-model            # created with: ollama create my-model -f Modelfiles/my-model
  #   source: local-gguf
  #   tools: unknown

  # --- Non-Ollama server (LM Studio, llama.cpp); added in Lesson 13 ---
  # lmstudio-model:
  #   backend: openai
  #   base_url: http://localhost:1234/v1
  #   name: <model id shown by the server>
  #   tools: unknown
```

### 2.2 Backend interface — `backends/base.py`

All backends return the same shape, so `loop.py` does not care which one is active.

```python
class Backend:
    def chat(self, messages: list[dict], tools: list) -> Reply: ...

# Reply = text: str | None, tool_calls: list[ToolCall]
# ToolCall = name: str, arguments: dict
```

- `ollama_backend.py` — wraps `ollama.chat(...)`. Covers Ollama-library models, Hugging Face GGUF and local GGUF.
- `openai_backend.py` — talks to any OpenAI-compatible server over HTTP. Covers LM Studio, llama.cpp `server`, vLLM (WSL). Tool descriptions are built from the Python functions by `schema.py`.

### 2.3 Fallback for models without tool support

If a model is marked `tools: false`, the backend switches to **prompted JSON mode**: the system prompt describes the tools and asks for a reply like `{"tool": "...", "args": {...}}`, which the backend parses. Weaker than native tool calling, but it lets any chat model act as an agent.

### 2.4 Checklist: adding a new model

1. Get it into Ollama:
   - Ollama library: `ollama pull <name>`
   - Hugging Face: `ollama pull hf.co/<user>/<repo>:<quant>` (GGUF repos only; prefer `Q4_K_M`)
   - Local file: write `Modelfiles/<name>` with `FROM ./path/to/model.gguf`, then `ollama create <name> -f Modelfiles/<name>`
2. Check VRAM: the file should be under ~9 GB. After first run, `ollama ps` must show `100% GPU`.
3. Add an entry to `models.yaml` with `tools: unknown`.
4. Run `python tests/tool_call_check.py --model <key>`. Set `tools: true` or `false` from the result.
5. Use it: `python -m agent.main --model <key>`, or change `default:`.

---

## 3. Milestones

### Phase 1 — Get it running
- [ ] Install Ollama (latest; needed for the Blackwell GPU) and update the NVIDIA driver
- [ ] `ollama pull qwen3:8b`; confirm `ollama ps` shows `100% GPU`
- [ ] Create a venv (Python 3.12 if packages fail on 3.14); `pip install ollama pyyaml`
- [ ] Run the starter `agent.py` as-is and try a few tasks

### Phase 2 — Restructure for model swapping
- [ ] Create the folder layout from section 1
- [ ] Write `models.yaml` and `config.py`
- [ ] Write `backends/base.py` and `ollama_backend.py`
- [ ] Move tools into `tools/`; move the loop into `loop.py`
- [ ] Add the `--model` CLI flag
- [ ] Write `tests/tool_call_check.py`

### Phase 3 — Try other models
- [ ] Compare `qwen3:8b` and `qwen3:14b` on the same 3–4 tasks (success rate, speed)
- [ ] Pull one Hugging Face GGUF model and run it through the checklist in 2.4
- [ ] Add the prompted-JSON fallback (2.3) if a model you like lacks tool support

### Phase 4 — Make it more useful (pick as needed)
- [ ] Decide the agent's main job (coding, file tasks, research, course work)
- [ ] Add tools for that job (e.g. search inside files, PDF reading, web fetch)
- [ ] Save chat history to disk; trim old messages when context fills
- [ ] Lock file tools to a working folder (sandbox)
- [x] `openai_backend.py` for LM Studio or llama.cpp (Lesson 13)

---

## 4. Safety rules (keep in every phase)

- `write_file` and `run_command` always ask `y/N` before acting.
- `MAX_STEPS` stops runaway loops.
- Download GGUF models only from well-known uploaders (e.g. `bartowski`, `unsloth`, official org repos).
- Never give the agent credentials or API keys.

---

## 5. Open decisions

- Main use case for the agent (drives which tools to add in Phase 4).
- Default model after the Phase 3 comparison.
- ~~Whether to add a non-Ollama backend at all.~~ Added in Lesson 13.
