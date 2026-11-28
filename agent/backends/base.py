from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)


class Backend:
    """Every model server must provide chat(). The agent loop only ever calls this."""

    def chat(self, messages: list, tools: list) -> Reply:
        raise NotImplementedError