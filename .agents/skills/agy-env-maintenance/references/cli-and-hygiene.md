# Fallback CLIs, MCP Mirroring & Windows Hygiene

- **npm 12 `allowScripts`:** Global CLIs that fetch native binaries in `postinstall` (e.g., `@opencode/cli`) exit `0` even when npm blocks install scripts, leaving a broken `.exe`. Re-run with `--allow-scripts=<pkg>` (e.g., `npm install -g --allow-scripts=@opencode/cli @opencode/cli`) and verify `<cli> --version`.
- **BOM-Free UTF-8 in PowerShell 5.1:** Never use `Set-Content -Encoding UTF8` for JSON/JSONC or CLI configs (PowerShell 5.1 writes a UTF-8 BOM). Use `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding $false))`.
- **MCP Mirroring Parity:** When adding or updating an MCP server, keep all three user-level configs in sync (never commit credentials):
  - Antigravity: `~/.gemini/config/mcp_config.json` (`mcpServers.<name>`)
  - OpenCode 2: `~/.config/opencode/opencode.jsonc` (`mcp.servers.<name>`, `type: "local"`, `command` array, `environment` object)
  - Copilot CLI: `~/.copilot/mcp-config.json` (`mcpServers.<name>`, strict JSON, `type: "local"`, `"tools": ["*"]`)
- **PowerShell 5.1 Inline Python:** Never nest `\"` inside `python -c "..."`; pipe a single-quoted here-string (`@'\n...\n'@ | python -`), and quote `?` URLs in `gh api "repos/.../releases?per_page=5"`.
- **Concurrent Git & Audit Hygiene:** Check `git status -sb` first (never auto-read `HANDOFF.md` or `handoffs/*.md`; load `handoffs/rp5-ports.md` only when referenced or asked about RP5/Android ports). Re-check live cache/file state immediately before pruning because sibling sessions may clean `conversations/` or `brain/` between turns. Stage and commit **only** your explicit file paths (avoid broad `git add -- .agents`) and never `git push` over another session's `[ahead N]` commits. For external repos, clone to `brain/<id>/scratch/`, set `user.email` to `15316948+dmillerzx@users.noreply.github.com` (`GH007`), push, and delete the clone.
