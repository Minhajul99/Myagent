import argparse

from .backends import make_backend
from .config import list_models, load_model_config
from .loop import run_agent
from .tools import TOOLS
from .tools.sandbox import set_workspace

SYSTEM_PROMPT = (
    "You are a careful assistant running on a Windows PC. "
    "You can only use files inside your workspace folder; all file paths are relative to it. "
    "Use the tools to look at files. "
    "Never guess what a file contains from its name: read it or search it. "
    "If what you find does not answer the question, keep looking before answering. "
    "Base your answer only on what the tools returned. Do not invent details. "
    "Before writing a file or running a command, say briefly what you are about to do. "
    "If you need information you do not have (for example the user's name), ask the user instead of using a placeholder. "
    "For PDFs: call pdf_info first, then read a few pages at a time with read_pdf. "
    "To find a topic in a PDF, use search_pdf, then read the pages it reports with read_pdf. "
    "search_files cannot see inside PDFs. "
    "When you summarize or answer from a PDF, cite the page numbers you used, like (p. 4)."
)


def main():
    parser = argparse.ArgumentParser(description="Local agent")
    parser.add_argument("--model", help="model key from models.yaml (default: the 'default' entry)")
    parser.add_argument("--list", action="store_true", help="list the models in models.yaml and exit")
    parser.add_argument("--workspace", default="workspace", help="the only folder the file tools may use")
    parser.add_argument("--no-shell", action="store_true", help="disable the run_command tool")
    args = parser.parse_args()

    if args.list:
        for key, m in list_models().items():
            print(f"{key:12} backend={m['backend']:8} name={m['name']:45} tools={m.get('tools')}")
        return

    workspace = set_workspace(args.workspace)

    tools = dict(TOOLS)
    if args.no_shell:
        tools.pop("run_command")

    key, model_cfg = load_model_config(args.model)
    if model_cfg.get("tools") is not True:
        print(f"Warning: tool support for '{key}' is '{model_cfg.get('tools')}'. Tools may not work.")
    backend = make_backend(model_cfg)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print(f"Local agent: {key} ({model_cfg['name']})")
    print(f"Workspace:   {workspace}")
    print(f"Tools:       {', '.join(tools)}")
    print("Type 'exit' to quit.")

    while True:
        try:
            user_input = input("\nyou> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if user_input.lower() in ("exit", "quit", "/bye"):
            break
        if not user_input:
            continue
        messages.append({"role": "user", "content": user_input})
        print(f"\nagent> {run_agent(backend, messages, tools)}")


if __name__ == "__main__":
    main()