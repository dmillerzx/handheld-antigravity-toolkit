---
name: agy-env-maintenance
description: Antigravity CLI (agy) and workspace efficiency runbook. Covers scripts/check_agy_health.py, conversation and orphaned brain cache pruning, SKILL.md progressive disclosure budgets, and hooks.json output contracts.
---

# Antigravity CLI & Workspace Maintenance

## Health Check & Cache Pruning
- Run `python scripts/check_agy_health.py` (or `--json`) for a zero-token audit of `agy` version, cache sizes, `AGENTS.md` / `SKILL.md` budgets, and hook lint status.
- Weekly scheduled task `AntigravityEnv_WeeklyHealthCheck` (Sundays 03:15 AM) writes output to `docs/review/agy_health_latest.txt`.
- To prune old sessions safely: `agy conversations clean --dry-run --keep-recent 25` (then `--yes`), then immediately re-run `python scripts/check_agy_health.py` and remove the newly orphaned UUID directories in `~/.gemini/antigravity-cli/brain/` whose IDs are absent from `conversations/`.
- Check for oversized `brain/<id>/scratch/` directories and `$env:TEMP\ts_matrix_*` test artifacts from idle/completed sessions and remove them once no process holds them.

## Skill & Hook Standards
- Keep `SKILL.md` entrypoints concise (`< 3 KB`) and move large tables/examples into `references/*.md`.
- `PostToolUse` hooks in `.agents/hooks.json` only accept `{}` or `{"overwriteResult": "..."}` on stdout.

## Fallback CLIs & Windows CLI Gotchas
- **npm 12 `allowScripts`:** Global CLIs that fetch native binaries in `postinstall` (e.g., `@opencode/cli`) exit `0` even when npm blocks install scripts, leaving a broken `.exe`. Re-run with `--allow-scripts=<pkg>` (e.g., `npm install -g --allow-scripts=@opencode/cli @opencode/cli`) and verify `<cli> --version`.
- **BOM-Free UTF-8 in PowerShell 5.1:** Never use `Set-Content -Encoding UTF8` for JSON/JSONC or CLI configs (PowerShell 5.1 writes a UTF-8 BOM). Use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding $false))`.
- **MCP Mirroring Parity:** When adding or updating an MCP server, keep all three user-level configs in sync (never commit credentials):
  - Antigravity: `~/.gemini/config/mcp_config.json` (`mcpServers.<name>`)
  - OpenCode 2: `~/.config/opencode/opencode.jsonc` (`mcp.servers.<name>`, `type: "local"`, `command` array, `environment` object)
  - Copilot CLI: `~/.copilot/mcp-config.json` (`mcpServers.<name>`, strict JSON, `type: "local"`, `"tools": ["*"]`)
- **PowerShell 5.1 Inline Python:** Never nest `\"` inside `python -c "..."`; pipe a single-quoted here-string (`@'\n...\n'@ | python -`), and quote `?` URLs in `gh api "repos/.../releases?per_page=5"`.
- **Concurrent Git Hygiene:** Check `git status -sb` first (never auto-read `HANDOFF.md` or `handoffs/*.md`; load `handoffs/rp5-ports.md` only when referenced or asked about RP5/Android ports); commit explicit paths (`git commit -m "..." -- <file>`) and never `git push` over another session's `[ahead N]` commits. For external repos, clone to `brain/<id>/scratch/`, set `user.email` to `15316948+dmillerzx@users.noreply.github.com` (`GH007`), push, and delete the clone.
