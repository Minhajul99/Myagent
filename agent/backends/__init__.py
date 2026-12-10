from .ollama_backend import OllamaBackend
from .openai_backend import OpenAIBackend

# backend name in models.yaml -> class that handles it
BACKENDS = {"ollama": OllamaBackend, "openai": OpenAIBackend}


def make_backend(model_cfg: dict):
    kind = model_cfg["backend"]
    if kind not in BACKENDS:
        raise SystemExit(f"Unknown backend '{kind}'. Known: {', '.join(BACKENDS)}")
    return BACKENDS[kind](model_cfg)  # each backend reads the settings it needs from its models.yaml entry
