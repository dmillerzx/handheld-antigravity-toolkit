---
name: agy-env-maintenance
description: Antigravity CLI (agy) and workspace efficiency runbook. Covers scripts/check_agy_health.py, conversation and orphaned brain cache pruning, oversized scratch and Defender drift checks, SKILL.md progressive disclosure budgets, and hooks.json output contracts.
---

# Antigravity CLI & Workspace Maintenance

## Health Check & Cache Pruning
- Run `python scripts/check_agy_health.py` (or `--json`) for a zero-token audit of `agy` version, conversation/brain cache sizes, oversized `brain/*/scratch/` (`> 500 MB`), workspace `scratch/` (`<= 200 MB`), root straggler files (`.bmp`, `.png`, `.sav`, `.log`, `.tmp`), `AGENTS.md` / `SKILL.md` budgets, hook lint status, Windows Defender exclusion drift (`\startup`, `\downloads`, `\temp`, `amtlib.dll`, `sppextcomobjhook.dll`), and local Google Workspace MCP OAuth token expiry (`tokens.json` 7-day Testing-mode countdown, warns at `<= 24h`).
- Weekly scheduled task `AntigravityEnv_WeeklyHealthCheck` (Sundays 03:15 AM) runs read-only and writes BOM-free UTF-8 output to `docs/review/agy_health_latest.txt` (does not auto-prune).
- To prune old sessions safely: `agy conversations clean --dry-run --keep-recent 25` (then `--yes`), then immediately re-run `python scripts/check_agy_health.py` and remove any newly orphaned UUID directories in `~/.gemini/antigravity-cli/brain/` whose IDs are absent from `conversations/`.
- Check for oversized `brain/<id>/scratch/` directories (including sparse capture dirs), orphaned `C:\Builds\*` spike builds, and `$env:TEMP\ts_matrix_*` test artifacts from idle/completed sessions and remove them once no process holds them.

## Skill & Hook Standards
- Keep `SKILL.md` entrypoints concise (`< 3 KB`) and move large tables/examples into `references/*.md`.
- `PostToolUse` hooks in `.agents/hooks.json` only accept `{}` or `{"overwriteResult": "..."}` on stdout.

## Progressive Reference
- **Fallback CLIs, MCP Mirroring & Windows Hygiene**: [references/cli-and-hygiene.md](./references/cli-and-hygiene.md)
  - npm 12 `--allow-scripts`, BOM-free UTF-8 in PowerShell 5.1, MCP mirroring parity (Antigravity / OpenCode 2 / Copilot CLI), PowerShell 5.1 inline Python, and concurrent git hygiene.
