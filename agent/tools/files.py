import difflib
import os
from pathlib import Path

from .safety import confirm
from .sandbox import SandboxError, safe_path


def list_dir(path: str = ".") -> str:
    """List the files and folders inside a directory in the workspace.

    Args:
        path: Directory to list, relative to the workspace. Use "." for the workspace itself.
    """
    try:
        return "\n".join(os.listdir(safe_path(path))) or "(empty folder)"
    except (SandboxError, OSError) as e:
        return f"error: {e}"


def read_file(path: str) -> str:
    """Read a text file in the workspace and return its contents.

    Args:
        path: File path, relative to the workspace.
    """
    try:
        with open(safe_path(path), encoding="utf-8", errors="replace") as f:
            return f.read()[:8000]
    except (SandboxError, OSError) as e:
        return f"error: {e}"


def search_files(text: str, path: str = ".") -> str:
    """Search the plain-text files in a workspace folder for a word or phrase. Returns file name, line number and the matching line. Does NOT search PDF files: use search_pdf for those.

    Args:
        text: The word or phrase to search for (case-insensitive).
        path: Folder to search, relative to the workspace. Use "." for the workspace itself.
    """
    try:
        folder = safe_path(path)
    except SandboxError as e:
        return f"error: {e}"
    hits, pdfs = [], []
    for name in os.listdir(folder):
        full = folder / name
        if not full.is_file():
            continue
        if full.suffix.lower() == ".pdf":
            pdfs.append(name)  # PDF text is compressed, so a plain-text search would miss it
            continue
        try:
            with open(full, encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f, 1):
                    if text.lower() in line.lower():
                        hits.append(f"{name}:{i}: {line.strip()}")
        except OSError:
            continue
    result = "\n".join(hits[:50]) or "no matches in text files"
    if pdfs:
        result += f"\n[NOT searched: {', '.join(pdfs)}. Use search_pdf on each PDF before saying something is absent.]"
    return result


def _lines(text: str) -> list:
    # Split on newlines only: splitlines() would also split on a lone \r and hide it from the preview
    lines = text.replace("\r\n", "\n").split("\n")
    return lines[:-1] if lines and lines[-1] == "" else lines


def write_preview(full: Path, content: str) -> str:
    """What the user sees before approving a write: the whole new file, or for an existing file the changes."""
    new_lines = _lines(content)
    if not full.exists():
        body = "\n".join(f"{n:4} | {line}" for n, line in enumerate(new_lines, 1)) or "(empty file)"
        return (
            f"create file {full} ({len(content)} characters, {len(new_lines)} lines)\n"
            f"  ----- full content -----\n{body}\n  ------------------------"
        )
    try:
        old = full.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        old = f"(could not read the current file: {e})"
    if old == content:
        return f"OVERWRITE {full} with identical content (no changes)"
    diff = difflib.unified_diff(_lines(old), new_lines, "current", "new", lineterm="", n=2)
    body = "\n".join(diff) or "(only line endings or the final newline change)"
    return (
        f"OVERWRITE existing file {full} ({len(old)} -> {len(content)} characters)\n"
        f"  ----- changes: '-' removed, '+' added -----\n{body}\n  ------------------------"
    )


def write_file(path: str, content: str) -> str:
    """Write text to a file in the workspace. Creates the file, or overwrites it if it already exists.

    Args:
        path: File path, relative to the workspace.
        content: The full text to put in the file.
    """
    try:
        full = safe_path(path)
    except SandboxError as e:
        return f"error: {e}"
    if full.is_dir():
        return f"error: {path} is a folder"
    denied = confirm(write_preview(full, content))
    if denied:
        return denied
    try:
        full.parent.mkdir(parents=True, exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} characters to {path}"
    except OSError as e:
        return f"error: {e}"