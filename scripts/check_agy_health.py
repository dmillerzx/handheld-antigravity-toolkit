"""Read-only weekly health check for Antigravity CLI & workspace efficiency.

Run manually (`python scripts/check_agy_health.py`) or from a weekly `/schedule`
digest to audit cache bloat, skill/rule budgets, and hook lint status with zero
token overhead.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
AGENTS_BUDGET_BYTES = 8192
SKILL_WARN_BYTES = 3072
SCRATCH_WARN_MB = 500.0
WORKSPACE_SCRATCH_WARN_MB = 200.0
GSUITE_TOKEN_WARN_HOURS = 24.0
GSUITE_TESTING_TTL_SECONDS = 7 * 86400
ROOT_STRAGGLER_EXTS = {".bmp", ".png", ".sav", ".log", ".tmp"}
DEFENDER_FLAG_SUBSTRINGS = (
    "\\startup",
    "\\downloads",
    "\\temp",
    "amtlib.dll",
    "sppextcomobjhook.dll",
)


def _check_gsuite_oauth_token(home: Path) -> dict:
    """Inspect local Google Workspace MCP OAuth token age with zero API calls."""
    tokens_path = home / ".config" / "google-workspace-mcp" / "tokens.json"
    if not tokens_path.is_file():
        return {"status": "missing", "hours_remaining": None, "expires_at": None}
    try:
        data = json.loads(tokens_path.read_text(encoding="utf-8"))
        mtime = tokens_path.stat().st_mtime
    except (OSError, ValueError):
        return {"status": "invalid", "hours_remaining": None, "expires_at": None}

    if not data.get("refresh_token"):
        return {"status": "invalid", "hours_remaining": None, "expires_at": None}

    expires_epoch: float | None = None
    rt_ttl = data.get("refresh_token_expires_in")
    if isinstance(rt_ttl, (int, float)) and rt_ttl > 0:
        expires_epoch = mtime + float(rt_ttl)
    elif isinstance(data.get("created_at"), str):
        try:
            created = datetime.fromisoformat(data["created_at"])
            expires_epoch = created.timestamp() + GSUITE_TESTING_TTL_SECONDS
        except ValueError:
            expires_epoch = None

    if expires_epoch is None:
        return {"status": "unknown", "hours_remaining": None, "expires_at": None}

    hours_rem = round((expires_epoch - time.time()) / 3600.0, 1)
    expires_iso = datetime.fromtimestamp(expires_epoch, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if hours_rem <= 0:
        status = "expired"
    elif hours_rem <= GSUITE_TOKEN_WARN_HOURS:
        status = "warn"
    else:
        status = "ok"
    return {"status": status, "hours_remaining": hours_rem, "expires_at": expires_iso}


def _dir_size_bytes(path: Path) -> int:
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                pass
    return total


def _run_cmd(args: list[str], cwd: Path | None = None, timeout: int = 10) -> tuple[int, str]:
    try:
        res = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return res.returncode, (res.stdout or res.stderr).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, str(exc)


def collect_report(repo_root: Path) -> dict:
    """Gather read-only workspace and Antigravity CLI health metrics."""
    home = Path.home()
    cli_dir = home / ".gemini" / "antigravity-cli"
    conv_dir = cli_dir / "conversations"
    brain_dir = cli_dir / "brain"
    changelog = cli_dir / "cache" / "CHANGELOG.md"

    _, agy_ver = _run_cmd(["agy", "--version"])

    latest_changelog = []
    if changelog.is_file():
        for line in changelog.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("## "):
                latest_changelog.append(line.removeprefix("## ").strip())
                if len(latest_changelog) >= 2:
                    break

    conv_files = list(conv_dir.glob("*")) if conv_dir.is_dir() else []
    conv_ids = {p.stem for p in conv_files if p.is_file()}
    conv_mb = round(sum(p.stat().st_size for p in conv_files if p.is_file()) / (1024 * 1024), 2)

    _, clean_preview = _run_cmd(["agy", "conversations", "clean", "--dry-run", "--keep-recent", "25"], timeout=15)
    clean_summary = clean_preview.splitlines()[0] if clean_preview else "unavailable"

    brain_dirs = [p for p in brain_dir.iterdir() if p.is_dir()] if brain_dir.is_dir() else []
    orphan_dirs = [p for p in brain_dirs if UUID_RE.match(p.name) and p.name not in conv_ids]
    brain_mb = round(_dir_size_bytes(brain_dir) / (1024 * 1024), 2) if brain_dir.is_dir() else 0.0
    orphan_mb = round(sum(_dir_size_bytes(p) for p in orphan_dirs) / (1024 * 1024), 2)
    oversized_scratch = []
    for p in brain_dirs:
        scratch_dir = p / "scratch"
        if scratch_dir.is_dir():
            s_mb = round(_dir_size_bytes(scratch_dir) / (1024 * 1024), 2)
            if s_mb > SCRATCH_WARN_MB:
                oversized_scratch.append({"id": p.name, "mb": s_mb})

    agents_md = repo_root / "AGENTS.md"
    agents_bytes = agents_md.stat().st_size if agents_md.is_file() else 0

    skills_dir = repo_root / ".agents" / "skills"
    oversized_skills = []
    skill_count = 0
    if skills_dir.is_dir():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            skill_count += 1
            size = skill_md.stat().st_size
            if size > SKILL_WARN_BYTES:
                oversized_skills.append({"skill": skill_md.parent.name, "bytes": size})

    hooks_py = [str(p) for p in sorted((repo_root / ".agents" / "hooks").glob("*.py"))]
    ruff_rc, ruff_out = _run_cmd(["ruff", "check", *hooks_py], cwd=repo_root) if hooks_py else (0, "no hooks")
    git_rc, git_out = _run_cmd(["git", "status", "--short"], cwd=repo_root)
    git_dirty = len(git_out.splitlines()) if git_rc == 0 and git_out else 0

    ws_scratch_dir = repo_root / "scratch"
    ws_scratch_mb = round(_dir_size_bytes(ws_scratch_dir) / (1024 * 1024), 2) if ws_scratch_dir.is_dir() else 0.0
    root_stragglers = sorted(
        p.name for p in repo_root.iterdir()
        if p.is_file() and p.suffix.lower() in ROOT_STRAGGLER_EXTS
    )

    def_rc, def_out = _run_cmd(
        ["powershell", "-NoProfile", "-Command", "(Get-MpPreference).ExclusionPath -join \"`n\""],
        timeout=10,
    )
    flagged_exclusions = []
    if def_rc == 0 and def_out:
        for line in def_out.splitlines():
            p = line.strip()
            low = p.lower()
            if p and any(tok in low for tok in DEFENDER_FLAG_SUBSTRINGS):
                flagged_exclusions.append(p)

    return {
        "agy_version": agy_ver,
        "latest_cached_changelog": latest_changelog,
        "auto_compact_override": os.environ.get("AGY_CLI_AUTO_COMPACT_OVERRIDE"),
        "conversations": {"count": len(conv_files), "mb": conv_mb, "clean_dry_run": clean_summary},
        "brain": {
            "dirs": len(brain_dirs),
            "mb": brain_mb,
            "orphan_dirs": len(orphan_dirs),
            "orphan_mb": orphan_mb,
            "oversized_scratch": oversized_scratch,
        },
        "agents_md": {"bytes": agents_bytes, "over_budget": agents_bytes > AGENTS_BUDGET_BYTES},
        "skills": {"count": skill_count, "oversized": oversized_skills},
        "hooks_ruff_ok": ruff_rc == 0,
        "hooks_ruff_output": ruff_out,
        "workspace_scratch": {"mb": ws_scratch_mb, "over_budget": ws_scratch_mb > WORKSPACE_SCRATCH_WARN_MB},
        "root_stragglers": root_stragglers,
        "git_dirty_count": git_dirty,
        "flagged_defender_exclusions": flagged_exclusions,
        "google_workspace_oauth": _check_gsuite_oauth_token(home),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Antigravity CLI & workspace health check.")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of human-readable text.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    report = collect_report(repo_root)

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    print("=== Antigravity CLI & Workspace Health ===")
    print(f"agy version          : {report['agy_version']} (latest cached changelog: {', '.join(report['latest_cached_changelog']) or 'n/a'})")
    print(f"Auto-compact override: {report['auto_compact_override'] or 'unset'}")
    conv = report["conversations"]
    print(f"Conversations        : {conv['count']} files ({conv['mb']} MB) | {conv['clean_dry_run']}")
    brain = report["brain"]
    print(f"Brain cache          : {brain['dirs']} dirs ({brain['mb']} MB) | {brain['orphan_dirs']} orphan dirs ({brain['orphan_mb']} MB)")
    big_scratch = ", ".join(f"{s['id']} ({s['mb']} MB)" for s in brain["oversized_scratch"]) or "none"
    print(f"Oversized scratch    : >{int(SCRATCH_WARN_MB)} MB -> {big_scratch}")
    agents = report["agents_md"]
    print(f"AGENTS.md size       : {agents['bytes']} bytes (budget < {AGENTS_BUDGET_BYTES}: {'OVER' if agents['over_budget'] else 'OK'})")
    oversized = ", ".join(f"{s['skill']} ({s['bytes']} B)" for s in report["skills"]["oversized"]) or "none"
    print(f"Skills ({report['skills']['count']})         : >{SKILL_WARN_BYTES} B -> {oversized}")
    print(f"Hooks ruff check     : {'PASS' if report['hooks_ruff_ok'] else 'FAIL'} ({report['hooks_ruff_output']})")
    ws_scratch = report["workspace_scratch"]
    print(f"Workspace scratch    : {ws_scratch['mb']} MB (budget <= {int(WORKSPACE_SCRATCH_WARN_MB)} MB: {'OVER' if ws_scratch['over_budget'] else 'OK'})")
    stragglers = ", ".join(report["root_stragglers"]) or "none"
    print(f"Root stragglers      : {stragglers}")
    flagged = ", ".join(report["flagged_defender_exclusions"]) or "none"
    print(f"Defender drift flags : {flagged}")
    gw = report["google_workspace_oauth"]
    gw_status = gw["status"].upper()
    gw_hrs = gw["hours_remaining"]
    if gw["status"] == "expired" and gw_hrs is not None:
        gw_detail = f"EXPIRED ({abs(gw_hrs)}h ago; run 'npx @dguido/google-workspace-mcp auth')"
    elif gw["status"] == "warn" and gw_hrs is not None:
        gw_detail = f"WARN ({gw_hrs}h left until 7d expiry; run 'npx @dguido/google-workspace-mcp auth')"
    elif gw["status"] == "ok" and gw_hrs is not None:
        gw_detail = f"OK ({round(gw_hrs / 24.0, 1)}d left until 7d expiry)"
    else:
        gw_detail = gw_status
    print(f"Google Workspace auth: {gw_detail}")
    print(f"Git dirty entries    : {report['git_dirty_count']}")
    return 0 if report["hooks_ruff_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
