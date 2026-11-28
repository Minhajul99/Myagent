import json

CHARS_PER_TOKEN = 3  # deliberately low: we overestimate the size and trim early
REMOVED = "[old tool result removed to save memory. Call the tool again if you need it.]"


def estimate_tokens(messages: list) -> int:
    """Rough size of a conversation in tokens."""
    chars = 0
    for m in messages:
        chars += len(m.get("content") or "")
        if m.get("tool_calls"):
            chars += len(json.dumps(m["tool_calls"]))
    return chars // CHARS_PER_TOKEN


def _blank(view: list, indexes: list, budget: int) -> None:
    """Replace tool results with a short note, oldest first, until the view fits."""
    for i in indexes:
        if estimate_tokens(view) <= budget:
            return
        if len(view[i]["content"]) > len(REMOVED):
            view[i] = {**view[i], "content": REMOVED}  # a new dict, so the history is untouched


def fit_to_budget(messages: list, budget: int) -> list:
    """Return a copy of the history that fits in `budget` tokens. `messages` is not changed."""
    view = list(messages)

    # 1. Cheapest loss: tool results from earlier questions.
    current = max((i for i, m in enumerate(view) if m["role"] == "user"), default=0)
    _blank(view, [i for i in range(current) if view[i]["role"] == "tool"], budget)

    # 2. Then whole old turns (question, tool calls and answer together). Keep the current one.
    while estimate_tokens(view) > budget:
        starts = [i for i, m in enumerate(view) if m["role"] == "user"]
        if len(starts) < 2:
            break
        del view[starts[0]:starts[1]]

    # 3. Last resort: results in the current turn that the model has already seen.
    last_reply = max((i for i, m in enumerate(view) if m["role"] == "assistant"), default=0)
    _blank(view, [i for i in range(last_reply) if view[i]["role"] == "tool"], budget)
    return view
