import os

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
    verb = "OVERWRITE existing file" if full.exists() else "create file"
    preview = content if len(content) <= 800 else content[:800] + "\n... (truncated)"
    denied = confirm(
        f"{verb} {full} ({len(content)} characters)\n"
        f"  ----- content -----\n{preview}\n  -------------------"
    )
    if denied:
        return denied
    try:
        full.parent.mkdir(parents=True, exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} characters to {path}"
    except OSError as e:
        return f"error: {e}"