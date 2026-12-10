import json

from agent.backends.openai_backend import _parse_arguments, to_openai_messages
from agent.backends.schema import function_to_tool
from agent.tools import TOOLS

results = []


def check(name: str, ok: bool):
    results.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}")


def main():
    # Tool descriptions built from the Python functions
    pdf = function_to_tool(TOOLS["read_pdf"])["function"]
    props = pdf["parameters"]["properties"]
    check("name and summary come from the function", pdf["name"] == "read_pdf" and pdf["description"].startswith("Extract"))
    check("int parameter becomes 'integer'", props["start_page"]["type"] == "integer")
    check("Args: text becomes the parameter description", props["path"]["description"].startswith("PDF file path"))
    check("only parameters without a default are required", pdf["parameters"]["required"] == ["path"])
    check("every tool converts", all(function_to_tool(f)["function"]["name"] == n for n, f in TOOLS.items()))

    # Our history -> OpenAI format
    history = [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "weather in Paris and Rome?"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "get_weather", "arguments": {"city": "Paris"}}},
            {"function": {"name": "get_weather", "arguments": {"city": "Rome"}}}]},
        {"role": "tool", "content": "sunny", "tool_name": "get_weather"},
        {"role": "tool", "content": "rain", "tool_name": "get_weather"},
        {"role": "assistant", "content": "Paris sunny, Rome rain."},
    ]
    out = to_openai_messages(history)
    calls = out[2]["tool_calls"]
    check("arguments are sent as a JSON string", json.loads(calls[0]["function"]["arguments"]) == {"city": "Paris"})
    check("each call gets its own id", calls[0]["id"] != calls[1]["id"])
    check("results answer their calls in order",
          (out[3]["tool_call_id"], out[4]["tool_call_id"]) == (calls[0]["id"], calls[1]["id"]))
    check("plain messages pass through", out[0] == {"role": "system", "content": "rules"} and out[5]["content"] == "Paris sunny, Rome rain.")
    check("history itself is not changed", "id" not in history[2]["tool_calls"][0])

    lost = to_openai_messages([{"role": "tool", "content": "x", "tool_name": "read_file"}])
    check("a result without a call is sent as text", lost[0]["role"] == "user" and "read_file" in lost[0]["content"])

    # Arguments coming back from the server
    check("JSON string arguments are read", _parse_arguments('{"city": "Paris"}') == {"city": "Paris"})
    check("broken JSON gives no arguments instead of crashing", _parse_arguments('{"city": ') == {})
    check("arguments already a dict are kept", _parse_arguments({"a": 1}) == {"a": 1})

    failed = results.count(False)
    print(f"\n{'All passed' if failed == 0 else f'{failed} FAILED'}")


if __name__ == "__main__":
    main()
