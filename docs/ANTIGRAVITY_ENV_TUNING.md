# Antigravity CLI & Workspace Tuning Log (2026-12-06)

This document records every optimization applied to the workspace and Antigravity CLI (`agy` v1.5.25) environment, along with exact revert instructions.

---

## 1. Summary of Changes & Measured Impact

| Area | Change Applied | Before | After |
| :--- | :--- | :--- | :--- |
| **CLI Cache** | Ran `agy conversations clean --keep-recent 25 --yes` | 136 conversations (1,731.73 MB) | 33 conversations (309.32 MB) — **1.39 GB reclaimed** |
| **Orphaned Brain Cache** | Removed 105 orphaned UUID dirs in `~/.gemini/antigravity-cli/brain` | 134 dirs (3,525.42 MB) | 29 dirs (356.95 MB) — **3.17 GB reclaimed** |
| **Auto-Compaction** | Set User env `AGY_CLI_AUTO_COMPACT_OVERRIDE=80%` | Default threshold | Proactively compacts at 80% context window |
| **Workspace Clutter** | Removed stray `U+F00D` (`/game/SaveGame`) & empty `_temp_mm/` | 2 stray temp/artifact dirs | Removed |
| **`.gitignore`** | Added `outrun2-decomp/` and `src_*/` nested repos | Nested C/C++ repos untracked in `git status` | Cleanly ignored |
| **Skill Progressive Disclosure** | Split 4 oversized `SKILL.md` files into lean entrypoints + `references/` | `adreno-gpu-drivers` (7.5 KB), `google-workspace-mcp` (6.7 KB), `homelab-infrastructure-audit` (4.8 KB), `chrome-cdp-automation` (4.5 KB) | `adreno-gpu-drivers` (1.1 KB), `google-workspace-mcp` (1.0 KB), `homelab-infrastructure-audit` (0.9 KB), `chrome-cdp-automation` (1.1 KB) — **~19.4 KB -> ~4.1 KB (~79% reduction on load)** |
| **PreToolUse Safety Gate** | Upgraded `.agents/hooks/safety_gate.py` | Only checked RP5 paths, monolithic scripts, force-push | Added PowerShell `gh` backtick guard, third-party `gh issue create` `force_ask`, and `.leak-patterns` staged diff scan |
| **PostToolUse Lint & Validator** | Upgraded `.agents/hooks/post_edit_lint.py` | Only ran `ruff` on `.py` | Added `.json` syntax validation and `.ps1` PowerShell AST syntax validation |
| **Auto-Compaction (2026-12-12)** | Updated User env `AGY_CLI_AUTO_COMPACT_OVERRIDE=250K` | `80%` | Fixed 250K-token compaction threshold |
| **CLI Settings (2026-12-12)** | Updated `~/.gemini/antigravity-cli/settings.json` (`verbosity: "low"`, `notifications: true`, `useAICredits: false`, Orchestrator Planner `Gemini 4 Neon (Medium)`) | Default verbosity/notifications/AI credits/Planner | Concise output, notifications enabled, `useAICredits` disabled, Neon Planner |
| **Fallback CLIs (2026-12-17)** | Installed PowerShell 7 (`pwsh`), GitHub Copilot CLI (`copilot`), and OpenCode 2 (`opencode`); configured `~/.config/opencode/opencode.jsonc`, mirrored MCP configs, added `HANDOFF.md` rule + `.gitignore` entries | Single-agent (`agy` only) | Zero-cost quota fallback CLIs sharing `AGENTS.md`, `.agents/skills/`, and mirrored MCP servers |
| **MCP Mirror Locations (2026-12-17)** | Mirrored active MCP servers (`google-workspace`) across all three user-level configs (never commit credentials) | Antigravity only (`~/.gemini/config/mcp_config.json`) | Keep `~/.gemini/config/mcp_config.json`, `~/.config/opencode/opencode.jsonc` (`mcp.servers.*`), and `~/.copilot/mcp-config.json` (`mcpServers.*`) in sync when adding new servers |
| **Weekly Audit Pass (2026-12-24)** | Trimmed `AGENTS.md`, refactored `external-markdown-staging/SKILL.md` under 3 KB, cleaned stray root artifacts & `scratch/`, updated `.gitignore` (`projects/`, `LATEST_TURN.md`, `*.idsig`), switched `run_weekly_agy_health.ps1` to BOM-free UTF-8, and extended `check_agy_health.py` with workspace `scratch/` & root-straggler checks (`b3bc065`) | `AGENTS.md` 7,889 B; `external-markdown-staging` 3,322 B; 27 dirty entries; stray root binaries & 303 MB `scratch/` | `AGENTS.md` 5,388 B (~625 tokens/turn saved); all 15 skills `< 3 KB`; `0` dirty entries; BOM-free weekly health report |

---

## 2. Revert Instructions

### Revert Workspace File Changes (Hooks, Skills, `.gitignore`)
All workspace file changes are standard Git-tracked edits (plus 4 new `references/*.md` files):

```powershell
# Revert hooks
git checkout -- .agents/hooks/safety_gate.py .agents/hooks/post_edit_lint.py

# Revert .gitignore
git checkout -- .gitignore

# Revert refactored skills and remove extracted reference files
git checkout -- `
  .agents/skills/adreno-gpu-drivers/SKILL.md `
  .agents/skills/google-workspace-mcp/SKILL.md `
  .agents/skills/homelab-infrastructure-audit/SKILL.md `
  .agents/skills/chrome-cdp-automation/SKILL.md

Remove-Item `
  .agents/skills/adreno-gpu-drivers/references/driver-matrix-and-boundaries.md, `
  .agents/skills/google-workspace-mcp/references/oauth-and-operations.md, `
  .agents/skills/homelab-infrastructure-audit/references/unifi-and-synology-endpoints.md, `
  .agents/skills/chrome-cdp-automation/references/cdp-launch-and-playwright.md
```

### Revert Environment Variable & Scheduled Task
```powershell
[Environment]::SetEnvironmentVariable("AGY_CLI_AUTO_COMPACT_OVERRIDE", $null, "User")
Unregister-ScheduledTask -TaskName "AntigravityEnv_WeeklyHealthCheck" -Confirm:$false
```

### Revert 2026-12-12 CLI Tuning (`AGY_CLI_AUTO_COMPACT_OVERRIDE` & `settings.json`)
```powershell
# Restore previous 80% threshold (or use $null to remove)
[Environment]::SetEnvironmentVariable("AGY_CLI_AUTO_COMPACT_OVERRIDE", "80%", "User")

# Remove 2026-12-12 overrides from ~/.gemini/antigravity-cli/settings.json
$settingsPath = "$env:USERPROFILE\.gemini\antigravity-cli\settings.json"
$cfg = Get-Content $settingsPath -Raw | ConvertFrom-Json
$cfg.PSObject.Properties.Remove("verbosity")
$cfg.PSObject.Properties.Remove("notifications")
$cfg.PSObject.Properties.Remove("useAICredits")
$cfg.PSObject.Properties.Remove("orchestrator")
$cfg | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
```

### Note on Non-Reversible Cleanups
- `agy conversations clean --keep-recent 25 --yes` permanently deleted 89 old main conversations and 17 subagent logs older than the 25 most recent conversations.
- 105 orphaned UUID directories in `~/.gemini/antigravity-cli/brain/` (matching already-deleted conversations) were permanently removed.
- The empty `_temp_mm/` and `/game/SaveGame` directories were empty/1-item artifact folders and were permanently removed.

---

## 3. Interactive Toggles & Trade-offs

1. **Orchestrator Mode (`/model`):**
   - Use `/model` → `Orchestrator` to pair a stronger `Planner` with a fast `Executor` (e.g., `Gemini 4 Hydrogen`) for multi-file refactors, or pick the same model/effort for both to run single-agent directly.
2. **Terminal Sandbox (`enableTerminalSandbox` / `agy --sandbox`):**
   - Kept `settings.json` on `"toolPermission": "always-proceed"` (paired with `safety_gate.py`) because `adb.exe` USB access and PowerShell workstation scripts require host/device access. For pure coding sessions, you can enable Windows AppContainer sandboxing anytime via `/config` or `agy --sandbox`.
3. **Optional RP5 Plugin Bundle:**
   - If you frequently switch between RP5 work and non-RP5 work (homelab, Google Workspace, workstation tuning), we can bundle the RP5 skills + hooks into `.agents/plugins/rp5-kit/` so you can toggle them with `agy plugin disable rp5-kit`.
4. **Weekly Health Check (`scripts/check_agy_health.py` & `AntigravityEnv_WeeklyHealthCheck`):**
   - Scheduled in Windows Task Scheduler (`AntigravityEnv_WeeklyHealthCheck`) every **Sunday at 03:15 AM** (15 min after `WorkstationTuning_WeeklyMaintenance`, with `StartWhenAvailable` enabled), executing [scripts/run_weekly_agy_health.ps1](../scripts/run_weekly_agy_health.ps1) and writing the latest report to `docs/review/agy_health_latest.txt`.
   - Run manually anytime with `python scripts/check_agy_health.py` (or `--json`).
   - Optionally pair with `/schedule` (weekly, read-only) using:
     `Read docs/review/agy_health_latest.txt, check antigravity.google/docs/changelog.md for new agy releases, and summarize any recommended cache cleanups or setup improvements without editing files.`
