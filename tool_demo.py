import os
import ollama

MODEL = "qwen3:8b"


# 1. A normal Python function. This is the "tool".
def list_dir(path: str = ".") -> str:
    """List the files and folders inside a directory.

    Args:
        path: The directory to list. Use "." for the current folder.
    """
    return "\n".join(os.listdir(path))


messages = [{"role": "user", "content": "What files are in the current folder?"}]

# 2. Round 1: send the question AND the list of available tools.
response = ollama.chat(model=MODEL, messages=messages, tools=[list_dir])
print("ROUND 1 text:      ", repr(response.message.content))
print("ROUND 1 tool_calls:", response.message.tool_calls)

# 3. Save the model's reply (its tool request) into the conversation.
messages.append(response.message)

# 4. Run each tool the model asked for, and add the result to the conversation.
for call in response.message.tool_calls or []:
    result = list_dir(**call.function.arguments)
    print("TOOL RESULT:\n" + result)
    messages.append({"role": "tool", "content": result, "tool_name": call.function.name})

# 5. Round 2: the model now sees the tool result and writes the final answer.
response = ollama.chat(model=MODEL, messages=messages, tools=[list_dir])
print("ROUND 2 answer:", response.message.content)