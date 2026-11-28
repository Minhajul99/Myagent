import os
import ollama

MODEL = "qwen3:14b"
MAX_STEPS = 10  # safety limit so a confused model can't loop forever


# ---------- Tools ----------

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
            return f.read()[:8000]  # cap: context is only 4096 tokens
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

# Registry: maps the name the model uses -> the real Python function
TOOLS = {"list_dir": list_dir, "read_file": read_file, "search_files": search_files}

# ---------- The loop ----------

def run_agent(question: str) -> str:
    messages = [
      {"role": "system", "content": (
        "You are a careful assistant. Use the tools to look at files. "
        "Never guess what a file contains from its name: read it. "
        "If what you read does not answer the question, keep looking at other files before answering. "
        "Base your answer only on what the tools returned. Do not invent details."
        )},
      {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):
        response = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()))
        msg = response.message
        messages.append(msg)

        # Exit condition: no tool requested -> this is the final answer
        if not msg.tool_calls:
            return msg.content

        # Otherwise run every requested tool and feed results back
        for call in msg.tool_calls:
            name = call.function.name
            args = call.function.arguments
            print(f"[step {step}] {name}({args})")

            func = TOOLS.get(name)
            if func is None:
                result = f"error: no tool named {name}"
            else:
                try:
                    result = func(**args)
                except TypeError as e:  # model sent wrong/missing arguments
                    result = f"error: bad arguments: {e}"

            messages.append({"role": "tool", "content": result, "tool_name": name})

    return "Stopped: reached MAX_STEPS without a final answer."


if __name__ == "__main__":
    question = "Find the Python file that asks the model about a GPU, read it, and explain what it does."
    print("\n" + run_agent(question))