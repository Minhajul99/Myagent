import os
import subprocess
import ollama

MODEL = "qwen3:14b"
NUM_CTX = 8192   # context window in tokens; memory needs more room than 4096
MAX_STEPS = 10

SYSTEM_PROMPT = (
    "You are a careful assistant running on a Windows PC. Use the tools to look at files. "
    "Never guess what a file contains from its name: read it or search it. "
    "If what you find does not answer the question, keep looking before answering. "
    "Base your answer only on what the tools returned. Do not invent details. "
    "Before writing a file or running a command, say briefly what you are about to do."
    "If you need information you do not have (for example the user's name), ask the user instead of using a placeholder."
)


# ---------- Safety helper ----------

def confirm(action: str) -> str | None:
    """Ask the human first. Returns None if allowed, or a denial message for the model."""
    answer = input(f"\n  [agent wants to] {action}\n  Allow? [y/N] ").strip().lower()
    if answer == "y":
        return None
    reason = input("  Reason (optional, sent to the agent): ").strip()
    return f"user denied this action. Reason: {reason}" if reason else "user denied this action (no reason given)"


# ---------- Read-only tools (no confirmation) ----------

def list_dir(path: str = ".") -> str:
    """List the files and folders inside a directory.

    Args:
        path: The directory to list. Use "." for the current folder.
    """
    try:
        return "\n".join(os.listdir(path)) or "(empty folder)"
    except OSError as e:
        return f"error: {e}"


def read_file(path: str) -> str:
    """Read a text file and return its contents.

    Args:
        path: Path of the file to read.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()[:8000]
    except OSError as e:
        return f"error: {e}"


def search_files(text: str, path: str = ".") -> str:
    """Search every file in a folder for a word or phrase. Returns file name, line number and the matching line.

    Args:
        text: The word or phrase to search for (case-insensitive).
        path: The folder to search. Use "." for the current folder.
    """
    hits = []
    for name in os.listdir(path):
        full = os.path.join(path, name)
        if not os.path.isfile(full):
            continue
        try:
            with open(full, encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f, 1):
                    if text.lower() in line.lower():
                        hits.append(f"{name}:{i}: {line.strip()}")
        except OSError:
            continue
    return "\n".join(hits[:50]) or "no matches"


# ---------- Tools that change things (always confirm) ----------

def write_file(path: str, content: str) -> str:
    """Write text to a file. Creates the file, or overwrites it if it already exists.

    Args:
        path: Path of the file to write.
        content: The full text to put in the file.
    """
    verb = "OVERWRITE existing file" if os.path.exists(path) else "create file"
    preview = content if len(content) <= 800 else content[:800] + "\n... (truncated)"
    denied = confirm(
        f"{verb} {path} ({len(content)} characters)\n"
        f"  ----- content -----\n{preview}\n  -------------------"
    )
    if denied:
        return denied
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} characters to {path}"
    except OSError as e:
        return f"error: {e}"


def run_command(command: str) -> str:
    """Run a command in Windows PowerShell and return its output.

    Args:
        command: The PowerShell command to run.
    """
    denied = confirm(f"run PowerShell command: {command}")
    if denied:
        return denied
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        return "error: command timed out after 60 seconds"
    output = (r.stdout + r.stderr).strip()
    return output[:4000] or f"(no output, exit code {r.returncode})"


TOOLS = {
    "list_dir": list_dir,
    "read_file": read_file,
    "search_files": search_files,
    "write_file": write_file,
    "run_command": run_command,
}


# ---------- Agent loop (now works on a shared conversation) ----------

def run_agent(messages: list) -> str:
    for step in range(1, MAX_STEPS + 1):
        response = ollama.chat(
            model=MODEL,
            messages=messages,
            tools=list(TOOLS.values()),
            options={"num_ctx": NUM_CTX},
        )
        msg = response.message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content

        for call in msg.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"  [step {step}] {name}({args})")

            func = TOOLS.get(name)
            if func is None:
                result = f"error: no tool named {name}"
            else:
                try:
                    result = func(**args)
                except TypeError as e:
                    result = f"error: bad arguments: {e}"

            messages.append({"role": "tool", "content": result, "tool_name": name})

    return "Stopped: reached MAX_STEPS without a final answer."


# ---------- Chat session ----------

def main():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print(f"Local agent ({MODEL}). Type 'exit' to quit.")

    while True:
        try:
            user_input = input("\nyou> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})
        answer = run_agent(messages)
        print(f"\nagent> {answer}")


if __name__ == "__main__":
    main()