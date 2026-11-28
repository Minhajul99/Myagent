import subprocess

from .safety import confirm
from .sandbox import get_workspace


def run_command(command: str) -> str:
    """Run a command in Windows PowerShell and return its output.

    Args:
        command: The PowerShell command to run.
    """
    denied = confirm(f"run PowerShell command: {command}")
    if denied:
        return denied
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, timeout=60,
            cwd=str(get_workspace()),
        )
    except subprocess.TimeoutExpired:
        return "error: command timed out after 60 seconds"
    output = (r.stdout + r.stderr).strip()
    return output[:4000] or f"(no output, exit code {r.returncode})"