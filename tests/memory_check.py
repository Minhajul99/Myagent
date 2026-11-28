from agent.memory import REMOVED, estimate_tokens, fit_to_budget

SYSTEM = {"role": "system", "content": "rules"}


def turn(question: str, result_size: int = 0) -> list:
    """Build one fake turn: question, optional tool call and result, then the answer."""
    msgs = [{"role": "user", "content": question}]
    if result_size:
        msgs.append({"role": "assistant", "content": "",
                     "tool_calls": [{"function": {"name": "read_file", "arguments": {}}}]})
        msgs.append({"role": "tool", "content": "x" * result_size, "tool_name": "read_file"})
    msgs.append({"role": "assistant", "content": "answer"})
    return msgs


results = []


def check(name: str, ok: bool):
    results.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}")


def main():
    short = [SYSTEM] + turn("hi")
    check("short history is unchanged", fit_to_budget(short, 1000) == short)

    history = [SYSTEM] + turn("locker is 4711") + turn("read it", 9000) + turn("and now?")
    before = [dict(m) for m in history]
    view = fit_to_budget(history, 1000)
    check("old tool result is blanked first", any(m["content"] == REMOVED for m in view))
    check("old question survives", any(m["content"] == "locker is 4711" for m in view))
    check("view fits the budget", estimate_tokens(view) <= 1000)
    check("original history is untouched", history == before)

    chatty = [SYSTEM] + turn("a" * 3000) + turn("b" * 3000) + turn("newest")
    view = fit_to_budget(chatty, 500)
    check("system prompt is kept", view[0] == SYSTEM)
    check("current question is kept", any(m["content"] == "newest" for m in view))
    check("trimmed history restarts at a question", view[1]["role"] == "user")

    unseen = [SYSTEM] + turn("read it", 6000)[:-1]  # no answer yet: the model has not seen the result
    view = fit_to_budget(unseen, 500)
    check("unseen tool result is never blanked", view[-1]["content"] == "x" * 6000)

    failed = results.count(False)
    print(f"\n{'All passed' if failed == 0 else f'{failed} FAILED'}")


if __name__ == "__main__":
    main()
