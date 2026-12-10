import json
import os
import re
from urllib.parse import urlparse

import httpx

from .base import Backend, Reply, ToolCall
from .schema import function_to_tool

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
THINK = re.compile(r"<think>.*?</think>", re.DOTALL)  # some servers leave the model's reasoning in the text


def to_openai_messages(messages: list) -> list:
    """Convert our history to the OpenAI format.

    Differences: each tool call needs an id, its arguments are a JSON string instead of a dict,
    and each tool result must name the id of the call it answers. Our history keeps no ids,
    so ids are made up here and matched in order: results follow their calls.
    """
    out, pending, count = [], [], 0
    for m in messages:
        role = m["role"]
        if role == "assistant" and m.get("tool_calls"):
            calls = []
            for c in m["tool_calls"]:
                count += 1
                call_id = f"call_{count}"
                pending.append(call_id)
                fn = c["function"]
                calls.append({"id": call_id, "type": "function",
                              "function": {"name": fn["name"], "arguments": json.dumps(fn.get("arguments") or {})}})
            out.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": calls})
        elif role == "tool":
            if pending:
                out.append({"role": "tool", "tool_call_id": pending.pop(0), "content": m["content"]})
            else:  # a result with no call before it: servers reject that, so pass it on as text
                out.append({"role": "user", "content": f"[result of {m.get('tool_name', 'a tool')}]\n{m['content']}"})
        else:
            out.append({"role": role, "content": m.get("content") or ""})
    return out


def _parse_arguments(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}  # the loop then reports "bad arguments" to the model
    return value if isinstance(value, dict) else {}


class OpenAIBackend(Backend):
    """Any server with an OpenAI-style /v1/chat/completions endpoint: LM Studio, llama.cpp, vLLM, Ollama's /v1."""

    def __init__(self, cfg: dict):
        self.name = cfg["name"]
        self.context = cfg.get("context", 4096)  # cannot be set from here: must match the server's setting
        self.url = cfg.get("base_url", "http://localhost:1234/v1").rstrip("/") + "/chat/completions"
        self.options = cfg.get("options") or {}  # extra request fields, such as temperature
        self.headers = {}
        key_env = cfg.get("api_key_env")
        if key_env:  # the key itself never goes in models.yaml, only the name of the variable holding it
            key = os.environ.get(key_env)
            if not key:
                raise SystemExit(f"Set the environment variable {key_env} to the API key for this model.")
            self.headers["Authorization"] = f"Bearer {key}"
        host = urlparse(self.url).hostname
        if host not in LOCAL_HOSTS:
            print(f"Note: this model runs on {host}. Your chats and file contents are sent there.")

    def chat(self, messages: list, tools: list) -> Reply:
        body = {"model": self.name, "messages": to_openai_messages(messages), **self.options}
        if tools:
            body["tools"] = [function_to_tool(t) for t in tools]
        try:
            r = httpx.post(self.url, json=body, headers=self.headers, timeout=300)
        except httpx.HTTPError as e:
            raise RuntimeError(f"cannot reach {self.url}: {e}") from e
        if r.status_code != 200:
            raise RuntimeError(f"server returned {r.status_code}: {r.text[:500]}")

        data = r.json()
        msg = data["choices"][0]["message"]
        calls = [ToolCall(c["function"]["name"], _parse_arguments(c["function"].get("arguments")))
                 for c in (msg.get("tool_calls") or [])]
        text = THINK.sub("", msg.get("content") or "").strip()
        return Reply(text=text, tool_calls=calls,
                     prompt_tokens=(data.get("usage") or {}).get("prompt_tokens", 0))
