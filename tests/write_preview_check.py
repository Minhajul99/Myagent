import tempfile

from agent.tools import files
from agent.tools.safety import visible
from agent.tools.sandbox import set_workspace

results = []
shown = []  # every preview the fake confirm was asked to show


def check(name: str, ok: bool):
    results.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} {name}")


def fake_confirm(answer: str):
    """Stand-in for the y/N prompt: records the preview, then allows (None) or denies."""
    def ask(action: str):
        shown.append(visible(action))
        return None if answer == "y" else "user denied this action (no reason given)"
    return ask


def main():
    long_text = "\n".join(f"line {n}: " + "x" * 40 for n in range(1, 101))  # about 5,000 characters
    with tempfile.TemporaryDirectory() as tmp:
        ws = set_workspace(tmp)

        files.confirm = fake_confirm("y")
        files.write_file("notes.md", long_text)
        check("new file: the last line is shown (no 800-character cut)", "line 100:" in shown[-1])
        check("new file: lines are numbered", " 100 | line 100:" in shown[-1])
        check("new file: approved write is saved", (ws / "notes.md").read_text(encoding="utf-8") == long_text)

        changed = long_text.replace("line 50: ", "line 50 CHANGED: ")
        files.confirm = fake_confirm("n")
        reply = files.write_file("notes.md", changed)
        preview = shown[-1]
        check("overwrite: preview says OVERWRITE", preview.startswith("OVERWRITE existing file"))
        check("overwrite: old line marked '-'", "\n-line 50: " in preview)
        check("overwrite: new line marked '+'", "\n+line 50 CHANGED: " in preview)
        check("overwrite: unchanged far-away lines are left out", "line 10:" not in preview)
        check("overwrite: denied write leaves the file unchanged",
              (ws / "notes.md").read_text(encoding="utf-8") == long_text)
        check("overwrite: denial is reported to the model", reply.startswith("user denied"))

        files.write_file("notes.md", long_text)
        check("identical content is called out", "no changes" in shown[-1])

        (ws / "folder").mkdir()
        before = len(shown)
        check("writing over a folder is refused without asking",
              files.write_file("folder", "x").startswith("error") and len(shown) == before)

        files.confirm = fake_confirm("y")
        files.write_file("trick.txt", "safe\x1b[2K\rfake line‮abc")
        check("escape codes, carriage returns and bidi controls are made visible",
              "\\x1b[2K\\x0dfake line\\u202eabc" in shown[-1])
        check("normal text, tabs and accents stay as they are", visible("a\tb café\n") == "a\tb café\n")

    failed = results.count(False)
    print(f"\n{'All passed' if failed == 0 else f'{failed} FAILED'}")


if __name__ == "__main__":
    main()
