import argparse

from agent.backends import make_backend
from agent.config import load_model_config


# A fake tool with a fixed answer, so results never depend on your files
def get_weather(city: str) -> str:
    """Get the current weather for a city.

    Args:
        city: Name of the city, for example "Paris".
    """
    return f"Sunny, 18 degrees Celsius in {city}"


TOOLS = [get_weather]


def test_calls_tool(backend):
    """Model should call get_weather with city=Paris."""
    msgs = [{"role": "user", "content": "What is the weather in Paris right now?"}]
    reply = backend.chat(msgs, TOOLS)
    ok = (
        len(reply.tool_calls) >= 1
        and reply.tool_calls[0].name == "get_weather"
        and "paris" in str(reply.tool_calls[0].arguments.get("city", "")).lower()
    )
    return ok, f"tool_calls={reply.tool_calls}"


def test_skips_tool(backend):
    """Model should answer directly, no tool."""
    msgs = [{"role": "user", "content": "What is 2 + 2? Answer with just the number."}]
    reply = backend.chat(msgs, TOOLS)
    ok = not reply.tool_calls and "4" in reply.text
    return ok, f"tool_calls={reply.tool_calls} text={reply.text[:60]!r}"


def test_uses_result(backend):
    """Given a tool result, model should answer from it (18 degrees)."""
    msgs = [
        {"role": "user", "content": "What is the weather in Paris right now?"},
        {"role": "assistant", "content": "",
         "tool_calls": [{"function": {"name": "get_weather", "arguments": {"city": "Paris"}}}]},
        {"role": "tool", "content": get_weather("Paris"), "tool_name": "get_weather"},
    ]
    reply = backend.chat(msgs, TOOLS)
    ok = not reply.tool_calls and "18" in reply.text
    return ok, f"text={reply.text[:80]!r}"


TESTS = [test_calls_tool, test_skips_tool, test_uses_result]


def main():
    parser = argparse.ArgumentParser(description="Check whether a model handles tool calls")
    parser.add_argument("--model", help="model key from models.yaml")
    parser.add_argument("--runs", type=int, default=3, help="times to repeat each test")
    args = parser.parse_args()

    key, cfg = load_model_config(args.model)
    backend = make_backend(cfg)
    print(f"Testing {key} ({cfg['name']}), {args.runs} runs per test\n")

    passed = total = 0
    for test in TESTS:
        wins = 0
        for i in range(args.runs):
            try:
                ok, detail = test(backend)
            except Exception as e:  # e.g. Ollama says "model does not support tools"
                ok, detail = False, f"error: {e}"
            wins += ok
            print(f"  {test.__name__} run {i + 1}: {'PASS' if ok else 'FAIL'}  {detail}")
        print(f"{test.__name__}: {wins}/{args.runs}\n")
        passed += wins
        total += args.runs

    print(f"TOTAL: {passed}/{total}")
    if passed == total:
        verdict = "true"
    elif passed < total / 2:
        verdict = "false"
    else:
        verdict = "unreliable (read the FAIL lines)"
    print(f"Suggested models.yaml value -> tools: {verdict}")


if __name__ == "__main__":
    main()