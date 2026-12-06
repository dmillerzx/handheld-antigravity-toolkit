---
name: agy-env-maintenance
description: Antigravity CLI (agy) and workspace efficiency runbook. Covers scripts/check_agy_health.py, conversation and orphaned brain cache pruning, SKILL.md progressive disclosure budgets, and hooks.json output contracts.
---

# Antigravity CLI & Workspace Maintenance

## Health Check & Cache Pruning
- Run `python scripts/check_agy_health.py` (or `--json`) for a zero-token audit of `agy` version, cache sizes, `AGENTS.md` / `SKILL.md` budgets, and hook lint status.
- Weekly scheduled task `AntigravityEnv_WeeklyHealthCheck` (Sundays 03:15 AM) writes output to `docs/review/agy_health_latest.txt`.
- To prune old sessions safely: `agy conversations clean --dry-run --keep-recent 25` (then `--yes`), and remove orphaned UUID directories in `~/.gemini/antigravity-cli/brain/` whose IDs are absent from `conversations/`.

## Skill & Hook Standards
- Keep `SKILL.md` entrypoints concise (`< 3 KB`) and move large tables/examples into `references/*.md`.
- `PostToolUse` hooks in `.agents/hooks.json` only accept `{}` or `{"overwriteResult": "..."}` on stdout.
