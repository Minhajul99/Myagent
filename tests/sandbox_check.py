from agent.tools.sandbox import SandboxError, safe_path, set_workspace

ws = set_workspace("workspace")
print(f"Workspace: {ws}\n")

# path -> should it be allowed?
cases = {
    "notes.txt": True,
    "sub/new.txt": True,
    str(ws / "notes.txt"): True,          # absolute, but inside
    "../plan.md": False,                  # climbs out
    "sub/../../plan.md": False,           # sneaky climb out
    "C:/Windows/win.ini": False,          # absolute, outside
    "../workspace_evil/x.txt": False,     # name starts the same, but different folder
}

failures = 0
for path, should_allow in cases.items():
    try:
        safe_path(path)
        allowed = True
    except SandboxError:
        allowed = False
    ok = allowed == should_allow
    failures += not ok
    print(f"{'OK  ' if ok else 'FAIL'} allowed={allowed!s:5}  {path}")

print(f"\n{'All passed' if failures == 0 else f'{failures} FAILED'}")