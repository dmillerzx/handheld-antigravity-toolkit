# AGENTS.md — Retroid Pocket 5 Workspace Agent Guidance

Welcome to the **Retroid Pocket 5 (RP5) Automated Provisioning Workspace**.

## 1. Hardware & Environment Context

- **Device**: Retroid Pocket 5 (RP5) | **SoC**: Snapdragon 865 (SM8250) | **GPU**: Adreno 650 | **OS**: Android 13 | **Display**: 5.5" 1080p AMOLED (60Hz)
- **Tools**: `platform-tools/adb.exe`, Python 3.12 (`python`), `git.exe`. Always read RP5 serial dynamically via `adb devices` and pass `adb -s <serial>`.

## 2. CANONICAL DEVICE STORAGE LAYOUT (STRICT)

```text
Internal storage   /sdcard/
└── bios/                         # BIOS copy (internal)

MicroSD            /storage/<SD_ID>/
├── bios/                         # Canonical BIOS (shared by all emulators)
├── ROMs/                         # One subfolder per system, managed by ES-DE (incl. xbox/)
├── ES-DE/                        # Frontend data (gamelists, media, settings)
├── RetroArch/                    # Configs, cores, joypad autoconfig, shaders
├── Saves_Backup/                 # Save, savestate & memory card backup mirrors
└── Games/Steam/                  # External DroidDeck Steam library
```

**Forbidden on device (internal or MicroSD)**: `Games/BIOS`, `BIOS/`, `Bios/`, `roms/` (lowercase), `Emulation/`, `/sdcard/ROMs`, `/sdcard/roms`, `/sdcard/Emulation`, or any new top-level MicroSD directory outside the 6 above. Never delete `Android/`. `/sdcard/Download/` is only for temporary staging (`rp5_master_obtainium.json`, Turnip drivers, Vita firmware, SAF picks).

## 3. Core Operational Invariants

1. **Surgical Operations Only (No Monolithic Provisioning)**: The RP5 is an active daily-driver console. NEVER autonomously run `setup_rp5.py --all`, `provision_all.ps1`, or broad `--hardware` passes. Never overwrite user-calibrated emulator configs (`GCPadNew.ini`, `WiimoteNew.ini`, controller profiles), Quick Settings, fan curves, or display calibration. Never elevate to High Performance mode (keep `performance_mode 1`).
2. **OLED Display Sleep Invariant**: Before concluding a turn or awaiting user input when interacting with the RP5, check `adb -s <serial> shell "dumpsys power | grep mWakefulness="`. If `mWakefulness=Awake`, press power (`input keyevent 26`) and verify `mWakefulness=Dozing` (`mHoldingDisplaySuspendBlocker=false`).
3. **Read-Only Audit & Ephemeral Cleanup**: Operate strictly read-only on production/homelab/cloud systems unless explicitly authorized. Never autonomously clean external drives (`D:`, `E:`, MicroSD) or active downloads. Terminate temp processes and delete temporary profiles/scratchpads before finishing.
4. **GitHub Issue, Release & Privacy Governance**: Never autonomously create issues on third-party upstream repos (`gh issue create` is allowed on `dmillerzx/*`, or on a specific third-party repo when the user grants explicit permission in the current request). Stage external markdown via `.\scripts\stage_clipboard.ps1` (flush-left). Never leak real names, work paths, or private hostnames (use repo-relative links, not absolute `file:///` paths, in committed Markdown). On Windows PowerShell CLI (`gh release` / `gh issue`), ALWAYS use `--notes-file` / `--body-file` (and ASCII hyphens ` - `) — never pass inline `--notes "..."` or `--body "..."` containing backticks, because PowerShell interprets `` `r ``, `` `n ``, `` `t ``, `` `0 `` as control bytes. On `gh release create`, pass `--latest` (and omit `--prerelease` unless intentionally staging a hidden pre-release) so `Latest` advances.
5. **High-Confidence Execution & Review**: When backed by deterministic tests/logs, proceed autonomously and present styled HTML reviews (`docs/review/<topic>.html`) with `file:///` links.
6. **Rule & Skill Budget Invariant**: Never duplicate rules across `AGENTS.md`, `GEMINI.md`, and `CLAUDE.md`. Keep `AGENTS.md` concise (< 8 KB); place domain-specific laws, tables, and multi-step runbooks in `.agents/skills/<name>/references/` for progressive disclosure.
7. **Windows PowerShell 5.1 Chaining**: `run_command` runs in Windows PowerShell 5.1 where `&&` is invalid; use `; if ($?) { ... }` for conditional command chaining.
8. **Package Update Parity (Play Store / Obtainium / Weekly Fallback)**: Whenever installing or updating a non-Play-Store app on the RP5, register it in `configs/rp5_master_obtainium.json` AND push its entry to Obtainium's live `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/<pkg>.json` (verify `consecutiveFailedChecks == 0` and exact package ID match, e.g., `org.ppsspp.ppsspp` not `ppssppvr`). If Obtainium cannot track it, document it in the weekly fallback list. Before uninstalling any app due to a signing-certificate mismatch, back up `/sdcard/Android/data/<pkg>/files/` first and restore it after reinstalling.
9. **Live Play-Testing & UI Automation on Port Updates**: Never ship or conclude an RP5/Android native port update based solely on a boot-to-title smoke test. Install on the connected RP5 (`adb -s <serial> install -r`) and verify active gameplay via kernel `evdev` (`/dev/input/event8`) plus Android UI dialogs/overlays via `scripts/android_ui.py`, checking runtime logs for zero faults/stalls before finishing (and powering down the OLED afterward).
10. **Copy-Paste Plain-Text Invariant**: When giving the user text to copy and paste into a live chat, SMS, or plain-text web form, present it inside a single-line ```text``` fenced code block with no `>` blockquote prefixes, Markdown formatting, or hard line breaks (use `external-markdown-staging` for multi-line Markdown).
11. **Human Writing (`ghost` Skill)**: Whenever drafting prose, bios, posts, or copy for the user to publish or send, run it through `.agents/skills/ghost/SKILL.md` so it reads naturally and avoids AI tells.

## 4. On-Demand Skills (Load When Relevant)

- **Provisioning, Emulator Specs, Package IDs & The 29 Laws**: [`.agents/skills/rp5-provisioning/SKILL.md`](.agents/skills/rp5-provisioning/SKILL.md)
- **ROM Packaging & Native Port Profiles**: [`.agents/skills/rom-and-port-staging/SKILL.md`](.agents/skills/rom-and-port-staging/SKILL.md)
- **RP5 Hardware, UI & OLED Sleep**: [`.agents/skills/rp5-device-control/SKILL.md`](.agents/skills/rp5-device-control/SKILL.md)
- **Qualcomm Adreno 650 Drivers**: [`.agents/skills/adreno-gpu-drivers/SKILL.md`](.agents/skills/adreno-gpu-drivers/SKILL.md)
- **Downstream Fork Governance & Releases**: [`.agents/skills/handheld-fork-governance/SKILL.md`](.agents/skills/handheld-fork-governance/SKILL.md)
- **Workstation Tuning**: [`.agents/skills/workstation-tuning/SKILL.md`](.agents/skills/workstation-tuning/SKILL.md)
- **YouTube Research**: [`.agents/skills/youtube-research/SKILL.md`](.agents/skills/youtube-research/SKILL.md)
- **Binary Reverse Engineering (REA)**: [`.agents/skills/reverse-engineer-anything/SKILL.md`](.agents/skills/reverse-engineer-anything/SKILL.md)
- **Google Workspace MCP**: [`.agents/skills/google-workspace-mcp/SKILL.md`](.agents/skills/google-workspace-mcp/SKILL.md)
- **Homelab Infrastructure Auditing**: [`.agents/skills/homelab-infrastructure-audit/SKILL.md`](.agents/skills/homelab-infrastructure-audit/SKILL.md)
- **DirectXbox-Recomp Titles, Audio, BLE Input & UWP**: [`.agents/skills/directxbox-recomp/SKILL.md`](.agents/skills/directxbox-recomp/SKILL.md)
- **Human Writing Engine (Ghost)**: [`.agents/skills/ghost/SKILL.md`](.agents/skills/ghost/SKILL.md)
## Session Handoffs (`HANDOFF.md`)
- For multi-step or ongoing work, maintain a concise `HANDOFF.md` at the repo root (overwrite it—do not append history; keep it under 40 lines).
- Update `HANDOFF.md` at natural milestones, before stopping, or whenever asked to "save state" / "handoff." Skip it for quick, single-turn tasks.
- Always include four short sections with exact file paths:
  1. **Done** (completed items + commit/files touched)
  2. **In Progress** (unfinished work, failing tests, or open bugs)
  3. **Next** (the exact next step to execute)
  4. **Decisions / Rejected** (approaches already ruled out so the next agent does not retry them)
- When starting a new session on ongoing work, check `HANDOFF.md` and `git status` first before asking clarifying questions.