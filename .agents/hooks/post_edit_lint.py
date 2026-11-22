"""PostToolUse auto-fixer for Python files using ruff (zero-token cleanup)."""
import json
import subprocess
import sys
from pathlib import Path


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") not in {"edit_file", "write_file"}:
        print("{}")
        return

    target = (tool_call.get("args") or {}).get("Path") or ""
    if target.endswith(".py") and Path(target).is_file():
        subprocess.run(
            ["ruff", "check", "--fix", "--quiet", target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )

    print("{}")


if __name__ == "__main__":
    main()
