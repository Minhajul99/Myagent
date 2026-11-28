"""Minimal local agent: Ollama model + tool-calling loop.

Setup:
    1. Install Ollama: https://ollama.com/download
    2. ollama pull qwen3:8b
    3. pip install ollama
    4. python agent.py
"""

import os
import subprocess

import ollama

MODEL = "qwen3:8b"  # qwen3:14b also fits in 12 GB VRAM; slower but better at tools
MAX_STEPS = 15      # stop runaway loops


def confirm(action: str) -> bool:
    return input(f"\n[agent wants to] {action}\nAllow? [y/N] ").strip().lower() == "y"


# --- Tools: docstrings + type hints become the schema the model sees ---------

def list_dir(path: str = ".") -> str:
    """List files and folders in a directory.

    Args:
        path: Directory path to list.
    """
    try:
        return "\n".join(sorted(os.listdir(path))) or "(empty)"
    except OSError as e:
        return f"error: {e}"


def read_file(path: str) -> str:
    """Read a text file and return its contents.

    Args:
        path: Path of the file to read.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()[:20000]  # cap so the context window does not overflow
    except OSError as e:
        return f"error: {e}"


def write_file(path: str, content: str) -> str:
    """Write text to a file, overwriting it if it exists.

    Args:
        path: Path of the file to write.
        content: Full text to write.
    """
    if not confirm(f"write {len(content)} chars to {path}"):
        return "user denied the write"
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return "ok"
    except OSError as e:
        return f"error: {e}"


def run_command(command: str) -> str:
    """Run a Windows shell command and return its output.

    Args:
        command: The command to run.
    """
    if not confirm(f"run: {command}"):
        return "user denied the command"
    try:
        r = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
        return (r.stdout + r.stderr)[:10000] or f"(exit code {r.returncode}, no output)"
    except subprocess.TimeoutExpired:
        return "error: timed out after 60 s"


TOOLS = {f.__name__: f for f in (list_dir, read_file, write_file, run_command)}

SYSTEM = (
    "You are a helpful local assistant on a Windows PC. "
    "Use the tools when you need to look at files or run commands. "
    f"Current directory: {os.getcwd()}"
)


# --- Agent loop ---------------------------------------------------------------

def run_turn(messages: list) -> None:
    for _ in range(MAX_STEPS):
        resp = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()))
        msg = resp.message
        messages.append(msg)

        if not msg.tool_calls:
            print(f"\nagent> {msg.content}")
            return

        for call in msg.tool_calls:
            name, args = call.function.name, call.function.arguments
            print(f"  [tool] {name}({args})")
            fn = TOOLS.get(name)
            try:
                result = fn(**args) if fn else f"error: unknown tool {name}"
            except TypeError as e:  # model sent bad arguments
                result = f"error: {e}"
            messages.append({"role": "tool", "content": str(result), "tool_name": name})

    print("\nagent> (stopped: hit MAX_STEPS)")


def main() -> None:
    messages = [{"role": "system", "content": SYSTEM}]
    print(f"Local agent on {MODEL}. Type 'exit' to quit.")
    while True:
        user = input("\nyou> ").strip()
        if user.lower() in {"exit", "quit"}:
            break
        if user:
            messages.append({"role": "user", "content": user})
            run_turn(messages)


if __name__ == "__main__":
    main()
