from .ollama_backend import OllamaBackend

# backend name in models.yaml -> class that handles it
BACKENDS = {"ollama": OllamaBackend}


def make_backend(model_cfg: dict):
    kind = model_cfg["backend"]
    if kind not in BACKENDS:
        raise SystemExit(f"Unknown backend '{kind}'. Known: {', '.join(BACKENDS)}")
    return BACKENDS[kind](
        name=model_cfg["name"],
        context=model_cfg.get("context", 4096),
        options=model_cfg.get("options"),
    )