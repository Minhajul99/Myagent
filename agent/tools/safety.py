def confirm(action: str) -> str | None:
    """Ask the human first. Returns None if allowed, or a denial message for the model."""
    answer = input(f"\n  [agent wants to] {action}\n  Allow? [y/N] ").strip().lower()
    if answer == "y":
        return None
    reason = input("  Reason (optional, sent to the agent): ").strip()
    return f"user denied this action. Reason: {reason}" if reason else "user denied this action (no reason given)"