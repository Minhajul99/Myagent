from pathlib import Path

import yaml

# models.yaml sits one folder above this file (the project root)
CONFIG_PATH = Path(__file__).resolve().parent.parent / "models.yaml"


def _load() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def list_models() -> dict:
    return _load()["models"]


def load_model_config(key: str | None = None) -> tuple[str, dict]:
    """Return (key, settings) for one model. No key = the 'default' entry."""
    cfg = _load()
    key = key or cfg["default"]
    if key not in cfg["models"]:
        raise SystemExit(f"Model '{key}' is not in models.yaml. Available: {', '.join(cfg['models'])}")
    return key, cfg["models"][key]