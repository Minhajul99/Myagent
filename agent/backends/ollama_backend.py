import ollama

from .base import Backend, Reply, ToolCall


class OllamaBackend(Backend):
    def __init__(self, name: str, context: int = 4096, options: dict | None = None):
        self.name = name
        self.options = {"num_ctx": context, **(options or {})}
        self.context = self.options["num_ctx"]

    def chat(self, messages: list, tools: list) -> Reply:
        response = ollama.chat(model=self.name, messages=messages, tools=tools, options=self.options)
        msg = response.message
        calls = [ToolCall(c.function.name, dict(c.function.arguments)) for c in (msg.tool_calls or [])]
        return Reply(text=msg.content or "", tool_calls=calls,
                     prompt_tokens=response.prompt_eval_count or 0)