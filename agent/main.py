import argparse

from .backends import make_backend
from .config import list_models, load_model_config
from .history import list_chats, load_chat, new_chat_name, save_chat
from .loop import run_agent
from .tools import TOOLS
from .tools.safety import visible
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


def print_chats():
    names = list_chats()
    if not names:
        print("No saved chats yet.")
    for name in names:
        questions = [m["content"] for m in load_chat(name) if m["role"] == "user"]
        first = " ".join(questions[0].split())[:60] if questions else ""
        print(f"{name:20} {len(questions):3} questions   {first}")


def main():
    parser = argparse.ArgumentParser(description="Local agent")
    parser.add_argument("--model", help="model key from models.yaml (default: the 'default' entry)")
    parser.add_argument("--list", action="store_true", help="list the models in models.yaml and exit")
    parser.add_argument("--workspace", default="workspace", help="the only folder the file tools may use")
    parser.add_argument("--no-shell", action="store_true", help="disable the run_command tool")
    parser.add_argument("--no-web", action="store_true", help="disable the fetch_page tool")
    parser.add_argument("--chats", action="store_true", help="list saved chats and exit")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--chat", help="continue the chat with this name, or start it")
    which.add_argument("--resume", action="store_true", help="continue the most recently saved chat")
    args = parser.parse_args()

    if args.list:
        for key, m in list_models().items():
            print(f"{key:16} backend={m['backend']:8} name={m['name']:45} tools={m.get('tools')}")
        return

    if args.chats:
        print_chats()
        return

    workspace = set_workspace(args.workspace)

    tools = dict(TOOLS)
    if args.no_shell:
        tools.pop("run_command")
    if args.no_web:
        tools.pop("fetch_page")

    key, model_cfg = load_model_config(args.model)
    if model_cfg.get("tools") is not True:
        print(f"Warning: tool support for '{key}' is '{model_cfg.get('tools')}'. Tools may not work.")
    backend = make_backend(model_cfg)

    saved = list_chats()
    if args.resume and saved:
        chat_name = saved[-1]
    else:
        chat_name = args.chat or new_chat_name()
    earlier = load_chat(chat_name)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + earlier
    questions = [m["content"] for m in earlier if m["role"] == "user"]
    status = f"resumed, {len(questions)} earlier questions" if earlier else "new"
    print(f"Local agent: {key} ({model_cfg['name']})")
    print(f"Workspace:   {workspace}")
    print(f"Tools:       {', '.join(tools)}")
    print(f"Chat:        {chat_name} ({status})")
    if questions:
        print(f"Last asked:  {' '.join(questions[-1].split())[:80]}")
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
        print(f"\nagent> {visible(run_agent(backend, messages, tools))}")
        try:
            save_chat(chat_name, messages)  # after every finished turn
        except OSError as e:
            print(f"  [history] WARNING: chat not saved: {e}")


if __name__ == "__main__":
    main()