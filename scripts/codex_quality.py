import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.MULTILINE)


def run_check(*args: str) -> str:
    result = subprocess.run(
        ["uv", "run", "--locked", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    if result.returncode:
        return result.stdout.decode(errors="replace")[-6000:] or f"{args[0]} exited with {result.returncode}"
    return ""


def main() -> None:
    event = json.load(sys.stdin)
    pending = ROOT / "build" / "codex" / f"{event['session_id']}.pending"
    if event["hook_event_name"] == "Stop":
        if not pending.exists():
            return
        errors = run_check("poe", "verify_hook")
        if errors and not event["stop_hook_active"]:
            reason = f"Fix the verification failures:\n{errors}"
            print(json.dumps({"decision": "block", "reason": reason}))
            return
        pending.unlink()
        if errors:
            print(json.dumps({"systemMessage": errors}))
        return

    paths = {
        (Path(event["cwd"]) / name.strip()).resolve()
        for name in PATCH_PATH.findall(event["tool_input"]["command"])
    }
    paths = {path for path in paths if path.is_relative_to(ROOT)}
    python_files = {path for path in paths if path.suffix in {".py", ".pyi"}}
    if not python_files and not paths.intersection({ROOT / "pyproject.toml", ROOT / "uv.lock"}):
        return

    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.touch()
    files = sorted(str(path) for path in python_files if path.is_file())
    if files:
        lint = run_check("ruff", "check", "--fix", *files)
        formatting = run_check("ruff", "format", *files)
        if lint or formatting:
            context = {"hookEventName": "PostToolUse", "additionalContext": lint + formatting}
            print(json.dumps({"hookSpecificOutput": context}))


if __name__ == "__main__":
    main()
