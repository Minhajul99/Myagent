import json
import os
import re
from datetime import datetime
from pathlib import Path

# Next to models.yaml and outside the workspace, so the agent's file tools cannot touch saved chats
CHAT_DIR = Path(__file__).resolve().parent.parent / "chats"


def chat_path(name: str) -> Path:
    """File for a chat name. Strict names stop a name like "../x" from leaving CHAT_DIR."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
        raise SystemExit(f"Invalid chat name '{name}'. Use letters, numbers, '-' and '_' only.")
    return CHAT_DIR / f"{name}.json"


def new_chat_name() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def save_chat(name: str, messages: list) -> None:
    """Write the conversation to disk. The system prompt is left out, so a resumed chat gets the current one."""
    path = chat_path(name)
    path.parent.mkdir(exist_ok=True)
    data = {
        "saved": datetime.now().isoformat(timespec="seconds"),
        "messages": [m for m in messages if m["role"] != "system"],
    }
    # Write a temporary file first, then swap it in: a crash cannot leave a half-written chat
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load_chat(name: str) -> list:
    """Return the saved messages, or an empty list if this chat does not exist yet."""
    path = chat_path(name)
    if not path.exists():
        return []
    try:
        messages = json.loads(path.read_text(encoding="utf-8"))["messages"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        # Stop here: continuing would overwrite the damaged file with an empty chat
        raise SystemExit(f"Cannot read {path}: {e}. The file was not changed.")
    return messages


def list_chats() -> list[str]:
    """Names of saved chats, oldest first."""
    files = sorted(CHAT_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime)
    return [p.stem for p in files]
