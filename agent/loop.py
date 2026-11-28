MAX_STEPS = 10


def run_agent(backend, messages: list, tools: dict) -> str:
    tool_list = list(tools.values())

    for step in range(1, MAX_STEPS + 1):
        reply = backend.chat(messages, tool_list)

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