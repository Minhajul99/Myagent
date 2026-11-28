from .memory import estimate_tokens, fit_to_budget

MAX_STEPS = 10
RESERVE_TOKENS = 2500  # room for the tool descriptions and the model's thinking and reply


def run_agent(backend, messages: list, tools: dict) -> str:
    tool_list = list(tools.values())
    budget = max(backend.context - RESERVE_TOKENS, 1000)

    for step in range(1, MAX_STEPS + 1):
        view = fit_to_budget(messages, budget)  # what the model sees; messages keeps everything
        if view != messages:
            print(f"  [memory] trimmed: ~{estimate_tokens(messages)} -> ~{estimate_tokens(view)} tokens")
        if estimate_tokens(view) > budget:
            print("  [memory] WARNING: still over budget. The model may not see everything.")

        reply = backend.chat(view, tool_list)
        print(f"  [context] {reply.prompt_tokens}/{backend.context} tokens")

        # Store the reply as a plain dict, so history doesn't depend on any one backend
        entry = {"role": "assistant", "content": reply.text}
        if reply.tool_calls:
            entry["tool_calls"] = [
                {"function": {"name": c.name, "arguments": c.arguments}} for c in reply.tool_calls
            ]
        messages.append(entry)

        if not reply.tool_calls:
            return reply.text

        for call in reply.tool_calls:
            print(f"  [step {step}] {call.name}({call.arguments})")
            func = tools.get(call.name)
            if func is None:
                result = f"error: no tool named {call.name}"
            else:
                try:
                    result = func(**call.arguments)
                except TypeError as e:
                    result = f"error: bad arguments: {e}"
            messages.append({"role": "tool", "content": result, "tool_name": call.name})

    return "Stopped: reached MAX_STEPS without a final answer." 