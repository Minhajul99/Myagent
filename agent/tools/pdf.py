import unicodedata

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from .sandbox import SandboxError, safe_path

MAX_CHARS = 10000  # about 2,500 tokens: leaves room in an 8192-token context


def _open(path: str) -> PdfReader:
    return PdfReader(safe_path(path))


def _normalize(text: str) -> str:
    # NFKC turns PDF ligatures such as the single "fi" character back into two letters
    return unicodedata.normalize("NFKC", text).lower()


def _forms(word: str) -> set:
    """The word plus its singular or plural, so "hubs" also finds "hub". Irregular plurals are not covered."""
    forms = {word}
    if len(word) > 4 and word.endswith("ies"):
        forms.update({word[:-3] + "y", word[:-1]})  # authorities -> authority, movies -> movie
    elif len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes")):
        forms.add(word[:-2])  # classes -> class
    elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        forms.add(word[:-1])  # hubs -> hub
    elif len(word) > 2 and word.endswith("y") and word[-2] not in "aeiou":
        forms.add(word[:-1] + "ies")  # authority -> authorities
    # Other plurals need nothing extra: "hub" is already inside "hubs"
    return forms


def _has(word: str, text: str) -> bool:
    return any(form in text for form in _forms(word))


def pdf_info(path: str) -> str:
    """Get basic info about a PDF in the workspace: number of pages and title. Call this before reading a PDF.

    Args:
        path: PDF file path, relative to the workspace.
    """
    try:
        reader = _open(path)
    except (SandboxError, OSError, PdfReadError) as e:
        return f"error: {e}"
    title = (reader.metadata.title if reader.metadata else None) or "(no title)"
    return f"{path}: {len(reader.pages)} pages, title: {title}"


def search_pdf(path: str, text: str) -> str:
    """Find which pages of a PDF in the workspace mention a word. Use this to locate a topic, then read those pages with read_pdf.

    Args:
        path: PDF file path, relative to the workspace.
        text: One or a few keywords (case-insensitive; singular and plural both match). A page matches only if it contains all of them.
    """
    words = _normalize(str(text)).split()
    if not words:
        return "error: text must contain at least one word"
    try:
        reader = _open(path)
        pages = [page.extract_text() or "" for page in reader.pages]
    except (SandboxError, OSError, PdfReadError) as e:
        return f"error: {e}"

    hits, partial, empty = [], [], 0
    for n, raw in enumerate(pages, 1):
        if not raw.strip():
            empty += 1
            continue
        page_text = _normalize(raw)
        found = sum(_has(word, page_text) for word in words)
        if found == len(words):
            lines = [line.strip() for line in raw.splitlines() if any(_has(w, _normalize(line)) for w in words)]
            hits.append(f"page {n}: " + " | ".join(lines[:2])[:150])
        elif found and any(len(w) > 3 and _has(w, page_text) for w in words):
            partial.append(str(n))  # short words such as "and" do not count on their own

    note = f"\n[{empty} page(s) have no extractable text and were not searched.]" if empty else ""
    if partial:
        note = f"\nPages with only some of the words (they may continue the topic): {', '.join(partial[:30])}" + note
    if not hits:
        return (
            f"No page of {path} contains all of: {', '.join(words)}. "
            "This does not prove the topic is absent: try a single keyword or a shorter form of the word." + note
        )
    more = f"\n[{len(hits) - 30} more matching pages not shown.]" if len(hits) > 30 else ""
    return f"{len(hits)} of {len(pages)} pages match:\n" + "\n".join(hits[:30]) + more + note


def read_pdf(path: str, start_page: int = 1, end_page: int = 0) -> str:
    """Extract the text of a PDF in the workspace for a range of pages. Long PDFs must be read a few pages at a time.

    Args:
        path: PDF file path, relative to the workspace.
        start_page: First page to read (1 = first page).
        end_page: Last page to read. 0 means read as far as the length limit allows.
    """
    try:
        reader = _open(path)
        start, end = int(start_page), int(end_page)
    except (SandboxError, OSError, PdfReadError, ValueError) as e:
        return f"error: {e}"

    total = len(reader.pages)
    if start < 1 or start > total:
        return f"error: start_page must be between 1 and {total}"
    end = total if end == 0 else min(end, total)

    parts, used, last = [], 0, start - 1
    for n in range(start, end + 1):
        text = (reader.pages[n - 1].extract_text() or "").strip()
        chunk = f"--- page {n} ---\n{text or '(no text on this page: it may be a scanned image)'}\n"
        if parts and used + len(chunk) > MAX_CHARS:
            break  # stop before overflowing; at least one page is always returned
        parts.append(chunk[:MAX_CHARS])
        used += len(chunk)
        last = n

    out = "".join(parts)
    if last < end:
        out += f"\n[Stopped at page {last} of {total} to save context. Call read_pdf again with start_page={last + 1}.]"
    return out
