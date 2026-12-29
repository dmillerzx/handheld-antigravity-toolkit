"""PostToolUse auto-fixer & syntax validator for .py, .json, and .ps1 files (zero-token)."""
import json
import subprocess
import sys
from pathlib import Path


def _validate_json(path: Path) -> str | None:
    try:
        json.loads(path.read_text(encoding="utf-8"))
        return None
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
        return f"WARNING: JSON syntax error in {path.name}: {exc}"


def _validate_ps1(path: Path) -> str | None:
    ps_script = (
        "$e = $null; "
        f"[System.Management.Automation.Language.Parser]::ParseFile('{str(path).replace(chr(39), chr(39)*2)}', [ref]$null, [ref]$e) | Out-Null; "
        "if ($e.Count -gt 0) { $e | ForEach-Object { $_.Message } | Write-Output; exit 1 }"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            check=False,
            capture_output=True,
            text=True,
            timeout=6,
        )
        if res.returncode != 0:
            msg = (res.stdout or res.stderr).strip().splitlines()[0]
            return f"WARNING: PowerShell syntax error in {path.name}: {msg}"
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError, ValueError):
        print("{}")
        return

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") not in {"edit_file", "write_file"}:
        print("{}")
        return

    target = (tool_call.get("args") or {}).get("Path") or ""
    path = Path(target)
    if not target or not path.is_file():
        print("{}")
        return

    if target.endswith(".py"):
        try:
            subprocess.run(
                ["ruff", "check", "--fix", "--quiet", target],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=8,
            )
        except (OSError, subprocess.SubprocessError):
            pass
    elif target.endswith(".json"):
        warn = _validate_json(path)
        if warn:
            print(json.dumps({"overwriteResult": warn}))
            return
    elif target.endswith(".ps1"):
        warn = _validate_ps1(path)
        if warn:
            print(json.dumps({"overwriteResult": warn}))
            return

    print("{}")


if __name__ == "__main__":
    main()
