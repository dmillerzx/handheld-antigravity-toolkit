"""PreToolUse safety gate for run_command (zero-token deterministic guardrail)."""
import json
import re
import sys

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
]


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        print("{}")
        return

    cmd = (tool_call.get("args") or {}).get("CommandLine") or ""

    for pattern, reason in DENY_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            print(json.dumps({"decision": "deny", "reason": reason}))
            return

    for pattern, reason in ASK_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            print(json.dumps({"decision": "force_ask", "reason": reason}))
            return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
