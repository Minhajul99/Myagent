import unicodedata


def visible(text: str) -> str:
    """Make hidden characters visible, so text from the model cannot hide or fake lines in the terminal.

    Escape codes can recolour or erase text, a carriage return can print over a line, and
    bidi controls can reorder it. Newlines and tabs are kept; the rest are shown as escapes.
    """
    out = []
    for ch in text.replace("\r\n", "\n"):
        if ch in "\n\t":
            out.append(ch)
        elif unicodedata.category(ch) in ("Cc", "Cf"):
            out.append(f"\\x{ord(ch):02x}" if ord(ch) < 0x100 else f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    return "".join(out)


def confirm(action: str) -> str | None:
    """Ask the human first. Returns None if allowed, or a denial message for the model."""
    answer = input(f"\n  [agent wants to] {visible(action)}\n  Allow? [y/N] ").strip().lower()
    if answer == "y":
        return None
    reason = input("  Reason (optional, sent to the agent): ").strip()
    return f"user denied this action. Reason: {reason}" if reason else "user denied this action (no reason given)"
