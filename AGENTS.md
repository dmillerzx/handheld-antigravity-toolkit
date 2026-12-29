# AGENTS.md — Retroid Pocket 5 Workspace Agent Guidance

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

1. **Surgical Operations Only**: RP5 is a daily-driver console. NEVER autonomously run `setup_rp5.py --all`, `provision_all.ps1`, or broad `--hardware` passes; never overwrite user-calibrated configs (`GCPadNew.ini`, `WiimoteNew.ini`, controller profiles, Quick Settings, fan curves, display calibration) or elevate to High Performance (keep `performance_mode 1`).
2. **OLED Sleep**: Before ending a turn or awaiting input after RP5 interaction, check `adb -s <serial> shell "dumpsys power | grep mWakefulness="`; if `Awake`, send `input keyevent 26` and verify `mWakefulness=Dozing` (`mHoldingDisplaySuspendBlocker=false`).
3. **Read-Only Audits & Cleanup**: Keep production/homelab/cloud systems read-only unless authorized. Never autonomously clean external drives (`D:`, `E:`, MicroSD) or active downloads. Kill temp processes and delete temp profiles/scratchpads before finishing.
4. **GitHub & Privacy**: Never autonomously open issues on third-party upstream repos (`dmillerzx/*` allowed; third-party only with explicit permission in the current request). Stage external Markdown flush-left via `.\scripts\stage_clipboard.ps1`. Never leak real names, work paths, or private hostnames (use repo-relative links in committed Markdown). In Windows PowerShell `gh release`/`gh issue`, always use `--notes-file`/`--body-file` and ASCII ` - ` (never inline backticks in `--notes`/`--body`). On `gh release create`, pass `--latest` (omit `--prerelease` unless staging hidden).
5. **High-Confidence Execution**: When backed by deterministic tests/logs, proceed autonomously and present styled HTML reviews (`docs/review/<topic>.html`) with `file:///` links.
6. **Rule & Skill Budget**: Do not duplicate rules across `AGENTS.md`, `GEMINI.md`, and `CLAUDE.md`. Keep `AGENTS.md` < 8 KB; put domain tables/runbooks in `.agents/skills/<name>/references/`.
7. **PowerShell 5.1 Chaining & Quoting**: `run_command` uses Windows PowerShell 5.1 (`&&` invalid); use `; if ($?) { ... }`. Never pass `\"` inside inline `python -c "..."` (write a scratch `.py` file instead).
8. **Package Update Parity**: Register non-Play-Store RP5 installs/updates in `configs/rp5_master_obtainium.json` AND push to `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/<pkg>.json` (verify `consecutiveFailedChecks == 0` and exact package ID, e.g., `org.ppsspp.ppsspp`). Otherwise log in the weekly fallback list. Back up `/sdcard/Android/data/<pkg>/files/` before uninstalling for a signing mismatch and restore after.
9. **Live Play-Testing on Port Updates**: Never ship an RP5/Android port update on a boot-to-title test alone. Install via `adb -s <serial> install -r`, verify active gameplay via kernel `evdev` (`/dev/input/event8`) and dialogs/overlays via `scripts/android_ui.py`, confirm zero faults/stalls in logs, then sleep the OLED.
10. **Copy-Paste Plain Text**: For live chat/SMS/plain-text forms, wrap text in a single-line ```text``` block with no `>`, Markdown, or hard breaks (use `external-markdown-staging` for multi-line Markdown).
11. **Human Writing (`ghost`)**: Route publishable/outgoing prose, bios, posts, and copy through `.agents/skills/ghost/SKILL.md`.
12. **Scratch Build Root (`C:\Builds`)**: Put all heavy CMake/NDK/recomp/Gradle spike builds and disc/asset extractions under Defender-excluded `C:\Builds\<project>\` (never `%TEMP%` / `AppData\Local\Temp`, which stays scanned by `MsMpEng`), and delete each spike subfolder when done.

## 4. On-Demand Skills & Session Handoffs

Load relevant skills from `.agents/skills/<name>/SKILL.md` (listed in `<skills>`): `rp5-provisioning` (29 Laws, package IDs, emulator specs), `rom-and-port-staging`, `rp5-device-control`, `adreno-gpu-drivers`, `handheld-fork-governance`, `workstation-tuning`, `youtube-research`, `reverse-engineer-anything`, `google-workspace-mcp`, `homelab-infrastructure-audit`, `directxbox-recomp`, `ghost`.

**Handoffs (`handoffs/`):** Never create root `HANDOFF.md`, and **never** auto-read `HANDOFF.md` or `handoffs/*.md` at session start. Store RP5/Android port state in `handoffs/rp5-ports.md` (load only when referenced/asked). Overwrite `handoffs/<topic>.md` (< 40 lines) at milestones with **Done**, **In Progress**, **Next**, **Decisions / Rejected** (exact paths).