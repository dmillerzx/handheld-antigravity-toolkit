"""PreToolUse safety gate for run_command (zero-token deterministic guardrail)."""
import json
import re
import subprocess
import sys
from pathlib import Path

# Commands that require explicit interactive user confirmation even under always-proceed.
ASK_PATTERNS = [
    (r"setup_rp5\.py\b[^\n]*--all\b", "Monolithic provisioning (setup_rp5.py --all) requires explicit user confirmation."),
    (r"setup_rp5\.py\b[^\n]*--hardware\b", "Broad hardware overwrite (setup_rp5.py --hardware) requires explicit user confirmation."),
    (r"provision_all\.ps1\b", "Monolithic provisioning (provision_all.ps1) requires explicit user confirmation."),
    (r"\bgit\s+push\b[^\n]*(--force\b|-f\b)[^\n]*\b(main|master)\b", "Force-pushing to main/master requires explicit user confirmation."),
]

# Strictly forbidden on-device storage paths & unsafe patterns.
DENY_PATTERNS = [
    (r"(/sdcard|/storage/[^/\s]+)/+Games/BIOS\b", "Forbidden RP5 path: Games/BIOS. Use /sdcard/bios/ or /storage/<SD_ID>/bios/."),
    (r"(/sdcard|/storage/[^/\s]+)/+Emulation\b", "Forbidden RP5 path: Emulation/. Use canonical /storage/<SD_ID>/ROMs/ or bios/."),
    (r"/sdcard/+ROMs\b", "Forbidden RP5 path: /sdcard/ROMs. ROMs must reside only on MicroSD in /storage/<SD_ID>/ROMs/."),
    (r"/sdcard/+roms\b", "Forbidden RP5 path: /sdcard/roms. ROMs must reside only on MicroSD in /storage/<SD_ID>/ROMs/."),
    (
        r"\bgh\s+(release|issue)\s+(create|edit|comment)\b[^\n]*--(notes|body)(?:=|\s+)['\"`]?[^\n]*`",
        "PowerShell 5.1 interprets backticks in inline --notes/--body as control bytes. Use --notes-file or --body-file instead.",
    ),
]


def _check_third_party_gh_issue(cmd: str) -> str | None:
    """Require confirmation when creating GitHub issues outside dmillerzx/*."""
    if not re.search(r"\bgh\s+issue\s+create\b", cmd, re.IGNORECASE):
        return None
    repo_match = re.search(r"(?:--repo|-R)(?:=|\s+)['\"]?([^'\"\s]+)", cmd)
    if repo_match and repo_match.group(1).lower().startswith("dmillerzx/"):
        return None
    return "Creating a GitHub issue on a non-dmillerzx/* (or unspecified) repo requires explicit user confirmation."


def _check_leak_patterns(cmd: str, cwd: str) -> str | None:
    """Scan staged git diff against .leak-patterns before commit or push."""
    if not re.search(r"\bgit\s+(commit|push)\b", cmd, re.IGNORECASE):
        return None
    leak_file = Path(cwd) / ".leak-patterns"
    if not leak_file.is_file():
        return None
    patterns = [
        line.strip()
        for line in leak_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not patterns:
        return None
    try:
        res = subprocess.run(
            ["git", "diff", "--cached", "--unified=0"],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    added_lines = "\n".join(
        line for line in res.stdout.splitlines() if line.startswith("+") and not line.startswith("+++")
    )
    for pat in patterns:
        if re.search(pat, added_lines, re.IGNORECASE):
            return f"Staged git diff matched .leak-patterns rule ({pat!r}). Remove sensitive data before committing/pushing."
    return None


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError, ValueError):
        print("{}")
        return

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        print("{}")
        return

    cmd = (tool_call.get("args") or {}).get("CommandLine") or ""
    cwd = payload.get("cwd") or "."

    for pattern, reason in DENY_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            print(json.dumps({"decision": "deny", "reason": reason}))
            return

    leak_reason = _check_leak_patterns(cmd, cwd)
    if leak_reason:
        print(json.dumps({"decision": "deny", "reason": leak_reason}))
        return

    for pattern, reason in ASK_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            print(json.dumps({"decision": "force_ask", "reason": reason}))
            return

    gh_reason = _check_third_party_gh_issue(cmd)
    if gh_reason:
        print(json.dumps({"decision": "force_ask", "reason": gh_reason}))
        return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
