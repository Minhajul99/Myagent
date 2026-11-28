from pathlib import Path

_workspace = Path("workspace").resolve()


class SandboxError(Exception):
    pass


def set_workspace(path: str) -> Path:
    """Choose the folder the agent is allowed to use. Creates it if missing."""
    global _workspace
    _workspace = Path(path).resolve()
    _workspace.mkdir(parents=True, exist_ok=True)
    return _workspace


def get_workspace() -> Path:
    return _workspace


def safe_path(path: str) -> Path:
    """Turn a path from the model into a real path inside the workspace, or refuse."""
    p = Path(path)
    full = (p if p.is_absolute() else _workspace / p).resolve()
    if not full.is_relative_to(_workspace):
        raise SandboxError(f"'{path}' is outside the workspace ({_workspace}). Access denied.")
    return full