---
name: directxbox-recomp
description: >-
  Runbook for DirectXbox-Recomp static recompilation titles (TimeSplitters 2,
  Future Perfect, etc.) across PC, Android ARM64, and Xbox Dev Mode (UWP).
  Covers XDK 5-byte thunk HLE binding, XAudio2 COM race fixes, Windows BLE Xbox
  controller fallback & SDL3 HIDAPI fix, NV2A rendering/widescreen fixes, dGPU
  selection, UWP WINAPI_FAMILY_APP constraints, and visual gameplay QA.
---

# DirectXbox-Recomp Title & Runtime Runbook

On-demand entrypoint for DirectXbox-Recomp titles across PC, Android ARM64, and Xbox Dev Mode (UWP).

## Core Invariants
- **Non-Intrusive QA Launch Contract**: Always set `RECOMP_GAME_DIR=<path>` (never omit it—omitting pops a modal dialog), `RECOMP_WINDOW_BACKGROUND=1`, `RECOMP_MUTE=1`, and isolated `RECOMP_SAVE_DIR` / `RECOMP_USER_DIR`.
- **Truncated BMP Guardrail**: Before calling `read_file` on `RECOMP_HLE_D3D8_DUMP` BMPs, check `Get-ChildItem <prefix>*.bmp | Select-Object Name, Length` and never read a partially written final frame (`< 921654` bytes at 640×480); inspect the second-to-last frame instead.
- **Direct Android `RecompActivity` Launch**: Pass `--es game_dir <path>` (`SetupActivity.KEY_GAME = "game_dir"`, not `"game"`) alongside `--es title_lib <path>`.

## Progressive References
- **XDK Thunks, XAudio2, BLE Gamepad, UWP (`WINAPI_FAMILY_APP`) & QA**: [`references/runtime-and-uwp.md`](./references/runtime-and-uwp.md)
- **NV2A Rendering, Widescreen, `d3d8_replay.exe` & dGPU/Config Sync**: [`references/rendering-and-qa.md`](./references/rendering-and-qa.md)
