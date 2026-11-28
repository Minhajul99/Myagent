from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0  # size of what the model was sent, counted by the server


class Backend:
    """Every model server must provide chat(). The agent loop only ever calls this."""

    context: int = 4096  # size of the model's context window, in tokens

    def chat(self, messages: list, tools: list) -> Reply:
        raise NotImplementedError