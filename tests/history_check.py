import tempfile
from pathlib import Path

from agent import history

results = []


def check(name: str, ok: bool):
    results.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}")


def stops(action) -> bool:
    """True if the action refuses with SystemExit."""
    try:
        action()
    except SystemExit:
        return True
    return False


def main():
    messages = [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "codename is BLUEBIRD, café, α"},
        {"role": "assistant", "content": "",
         "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "a.txt"}}}]},
        {"role": "tool", "content": "file text", "tool_name": "read_file"},
        {"role": "assistant", "content": "done"},
    ]

    # Use a throwaway folder so the test never touches your real chats
    with tempfile.TemporaryDirectory() as tmp:
        history.CHAT_DIR = Path(tmp) / "chats"

        check("missing chat loads as empty", history.load_chat("nothing") == [])
        history.save_chat("first", messages)
        loaded = history.load_chat("first")
        check("messages survive save and load", loaded == messages[1:])
        check("system prompt is not saved", all(m["role"] != "system" for m in loaded))
        check("no temporary file is left", not list(history.CHAT_DIR.glob("*.tmp")))

        history.save_chat("second", messages)
        check("both chats are listed", sorted(history.list_chats()) == ["first", "second"])

        for bad in ("../escape", "a/b", "a\\b", "", "x.json"):
            check(f"name {bad!r} is refused", stops(lambda: history.chat_path(bad)))

        broken = history.chat_path("broken")
        broken.write_text("{not json", encoding="utf-8")
        check("damaged file stops the program", stops(lambda: history.load_chat("broken")))
        check("damaged file is not changed", broken.read_text(encoding="utf-8") == "{not json")

    failed = results.count(False)
    print(f"\n{'All passed' if failed == 0 else f'{failed} FAILED'}")


if __name__ == "__main__":
    main()
