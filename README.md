# Myagent: a local AI agent

A small AI agent that runs on your own PC. The model runs in [Ollama](https://ollama.com), and a Python loop gives it tools: it can read and search files, read PDFs, write files and run commands. It asks before doing anything that changes your PC.

It was built step by step as a learning project.

## Features

- Local model, no API key. The model itself runs offline once downloaded.
- Agent loop with tool calling
- File tools locked to one workspace folder
- PDF reading and page search
- Confirmation (`y/N`) before writing files, running commands or opening web pages
- Models chosen in `models.yaml`, with no code changes
- Long conversations trimmed to fit the model's context
- Chats saved to disk and resumable

## Requirements

| Item | Tested with |
|---|---|
| Operating system | Windows 11 |
| GPU | NVIDIA RTX 5070 Ti Laptop, 12 GB VRAM |
| Ollama | 0.40.18 |
| Python | 3.13 (the code needs 3.10 or newer) |
| Disk space | 9.3 GB for `qwen3:14b`, 5.2 GB for `qwen3:8b` |

## Install

Install Ollama, then run:

```powershell
git clone https://github.com/Minhajul99/Myagent.git
cd Myagent
conda create -n myagent python=3.13
conda activate myagent
pip install -r requirements.txt
ollama pull qwen3:14b
```

A `venv` works too if you do not use conda.

## Run

Run from the project folder:

```powershell
python -m agent.main --no-shell
```

Type your question at `you>`. Type `exit` to quit.

| Option | What it does |
|---|---|
| `--model KEY` | Use a model from `models.yaml` |
| `--list` | List the configured models |
| `--workspace PATH` | Folder the file tools may use (default: `workspace`) |
| `--no-shell` | Turn off `run_command` |
| `--no-web` | Turn off `fetch_page` |
| `--chat NAME` | Continue the chat with this name, or start it |
| `--resume` | Continue the most recently saved chat |
| `--chats` | List saved chats |

Chat names may use letters, numbers, `-` and `_`.

### Example: study a PDF

Copy a PDF to `workspace\lecture.pdf`, then ask:

```
How many pages is lecture.pdf and what is its title?
Summarize pages 1 to 5 of lecture.pdf. Cite page numbers.
What does lecture.pdf say about hubs and authorities?
```

Check the cited pages. The model can be wrong.

## Tools

| Tool | What it does | Asks first |
|---|---|---|
| `list_dir` | List a workspace folder | No |
| `read_file` | Read a text file (first 8,000 characters) | No |
| `search_files` | Search text files (not PDFs) | No |
| `write_file` | Create or overwrite a file (shows full text or a diff first) | Yes |
| `pdf_info` | Page count and title of a PDF | No |
| `search_pdf` | Find the pages that mention words | No |
| `read_pdf` | Read a range of PDF pages | No |
| `run_command` | Run a PowerShell command | Yes |
| `fetch_page` | Open a web page and return its text | Yes |

`fetch_page` needs the Obscura headless browser, either on `PATH` or named in the `OBSCURA_PATH` environment variable. It goes online; start with `--no-web` to turn it off. It has not been tested yet in this project.

## Models

Models are defined in `models.yaml`.

| Key | Model | Context | Use |
|---|---|---|---|
| `qwen3-14b` (default) | `qwen3:14b` | 8,192 | General use |
| `qwen3-8b` | `qwen3:8b` | 8,192 | Faster, less reliable |
| `qwen3-8b-long` | `qwen3:8b` | 32,768 | Long documents (about 10 GB VRAM) |
| `qwen3-14b-small` | `qwen3:14b` | 5,120 | Demonstrates history trimming |
| `qwen3-8b-openai` | `qwen3:8b` | 4,096 | Same model through Ollama's OpenAI-compatible API |

To add a model:

1. Download it: `ollama pull <name>`. Hugging Face GGUF models use `ollama pull hf.co/<user>/<repo>:<quant>`.
2. Add an entry to `models.yaml` with `tools: unknown`.
3. Test it: `python -m tests.tool_call_check --model <key>`.
4. Set `tools:` to the result.
5. After loading it, check that `ollama ps` shows `100% GPU`.

### Other model servers

`backend: openai` works with any server that offers an OpenAI-style `/v1/chat/completions` endpoint, such as LM Studio, llama.cpp `llama-server` (start it with `--jinja` for tool calls) or vLLM. Set `base_url` to the server's `/v1` address and `name` to the model id the server shows. `models.yaml` has commented examples.

- `context` must match the context size set on the server. This backend cannot change it. Ollama's `/v1` endpoint uses 4,096 tokens.
- A cloud API also works, with `api_key_env` naming the environment variable that holds the key. Never put the key itself in `models.yaml`. A model that is not on `localhost` receives your chats and file contents, and the agent prints a note saying so.

## Safety

- The file and PDF tools cannot leave the workspace folder.
- **`run_command` is not sandboxed.** It runs with your user permissions. Read every command before you type `y`, or start with `--no-shell`.
- **`fetch_page` sends the address to a website.** An address can carry file contents out, so read it before you approve, or start with `--no-web`. `--no-shell` does not turn this tool off.
- Files and web pages can contain text that tries to give the model instructions.
- Before a write you see the whole new file, or for an existing file a diff of what changes. Hidden control characters in the preview are shown as escapes such as `\x1b`.
- Saved chats in `chats/` are unencrypted and include file contents. Git ignores `chats/` and `workspace/`.
- The older lesson scripts in the project root have no sandbox.

## Tests

| Command | Checks | Needs a model |
|---|---|---|
| `python -m tests.sandbox_check` | Paths cannot leave the workspace | No |
| `python -m tests.memory_check` | History trimming | No |
| `python -m tests.history_check` | Saving and loading chats | No |
| `python -m tests.pdf_search_check` | PDF search matches singular and plural | No |
| `python -m tests.write_preview_check` | Full write preview and diff | No |
| `python -m tests.openai_backend_check` | Tool descriptions and message format for OpenAI-style servers | No |
| `python -m tests.tool_call_check --model qwen3-8b` | The model calls tools correctly | Yes |

## Project layout

```
agent/
  main.py        command-line options and chat loop
  loop.py        agent loop
  memory.py      trims history to fit the context
  history.py     saves and loads chats
  config.py      reads models.yaml
  backends/      model servers (Ollama, OpenAI-compatible)
  tools/         file, PDF, shell and web tools, plus the sandbox
tests/           checks listed above
models.yaml      model list
plan.md          design notes
task.md          progress and known issues
agent.py, agent_v1.py, agent_v2.py, hello.py, tool_demo.py   lesson scripts
```

## Limitations

- Small local models can stop searching too early or invent details.
- `search_pdf` matches singular and plural ("hubs" finds "hub"), but not irregular plurals ("matrix" and "matrices") or other word forms.
- Scanned PDF pages have no text to read.
- Trimmed history is no longer visible to the model.
