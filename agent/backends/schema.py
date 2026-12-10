import inspect
import typing

# Python type -> JSON Schema type, the format OpenAI-style servers expect for tool parameters
JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object"}


def _arg_docs(doc: str) -> dict:
    """Read the 'Args:' section of a Google-style docstring into {name: description}."""
    docs, current, in_args = {}, None, False
    for line in doc.splitlines():
        stripped = line.strip()
        if stripped == "Args:":
            in_args = True
            continue
        if not in_args:
            continue
        if stripped.endswith(":") and " " not in stripped:
            break  # the next section, such as "Returns:"
        name, sep, text = stripped.partition(":")
        if sep and name.isidentifier():
            current = name
            docs[name] = text.strip()
        elif current and stripped:
            docs[current] += " " + stripped  # description continued on the next line
    return docs


def function_to_tool(func) -> dict:
    """Describe a Python function as an OpenAI-style tool, from its signature and docstring.

    The ollama package does this for us; other servers need it spelled out as JSON.
    """
    doc = inspect.getdoc(func) or ""
    summary = doc.split("Args:")[0].strip()
    arg_docs = _arg_docs(doc)
    hints = typing.get_type_hints(func)

    properties, required = {}, []
    for name, param in inspect.signature(func).parameters.items():
        prop = {"type": JSON_TYPES.get(hints.get(name), "string")}
        if name in arg_docs:
            prop["description"] = arg_docs[name]
        properties[name] = prop
        if param.default is inspect.Parameter.empty:
            required.append(name)

    return {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": summary,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }
