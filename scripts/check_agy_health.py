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
from pathlib import Path

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
AGENTS_BUDGET_BYTES = 8192
SKILL_WARN_BYTES = 3072
SCRATCH_WARN_MB = 500.0
WORKSPACE_SCRATCH_WARN_MB = 200.0
ROOT_STRAGGLER_EXTS = {".bmp", ".png", ".sav", ".log", ".tmp"}
DEFENDER_FLAG_SUBSTRINGS = (
    "\\startup",
    "\\downloads",
    "\\temp",
    "amtlib.dll",
    "sppextcomobjhook.dll",
)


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
    print(f"Git dirty entries    : {report['git_dirty_count']}")
    return 0 if report["hooks_ruff_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
