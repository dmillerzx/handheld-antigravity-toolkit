# DirectXbox-Recomp Runtime, Input, UWP & QA Contracts

## 1. XDK 5-Byte `E9` Tail-Jump Thunks (`tools/recomp/hle.py`)
- `hle.py` skips any XDK symbol whose body lacks a single `ret N`.
- On XDK 5849, `IDirectSoundStream_*` methods (e.g., `SetFrequency`, `SetMixBins`, `SetMixBinVolumes_8`, `SetRolloffCurve`, `SetI3DL2Source`) are 5-byte `E9 rel32` jumps into `CDirectSoundStream_*`.
- Leaving `IDirectSoundStream_SetFrequency` unbound causes 32 kHz music streams to play at 44.1 kHz (`1.38x` too fast).
- **Fix:** Resolve `0xE9` thunks inside the `DSOUND` section to `target = va + 5 + int32(rel32)` in `default_xdk_symbols.json` before lifting.

## 2. XAudio2 `RPC_E_CHANGED_MODE` Race & Gain
- `CoInitializeEx(nullptr, COINIT_MULTITHREADED)` returns `RPC_E_CHANGED_MODE` (`0x80010106`) if SDL3/D3D11 already initialized COM as STA on that thread.
- Treat `RPC_E_CHANGED_MODE` as non-fatal (`if (FAILED(hr) && hr != RPC_E_CHANGED_MODE)`) and only call `CoUninitialize()` when `SUCCEEDED(hr)`.

## 3. Windows Bluetooth LE Xbox One/Series Controllers (`VID 045E / PID 0B20`)
- Over BLE, Windows exposes `\\?\HID#{00001812-...}` (`XInput` returns `1167` disconnected). SDL3's `SDL_hidapi_xboxone.c` skips `\\?\HID#` unless `!device->is_bluetooth` is checked.
- Guard the `\\?\HID#` rejection with `!device->is_bluetooth` so SDL3 HIDAPI handles full 6-axis + independent LT/RT triggers + rumble over BLE, and keep `winmm` (`joyGetPosEx`) as a fallback in `recomp_pad.c`.
- Always close/quit `SDL_INIT_GAMEPAD` in a parent launcher/hub before spawning a child game process.

## 4. Xbox Dev Mode (UWP `WINAPI_FAMILY_APP`) Constraints
- `AddVectoredExceptionHandler` and `VirtualAlloc` are desktop-partition only and fail to compile under `WINAPI_FAMILY_APP`.
- Use `VirtualAllocFromApp(..., PAGE_NOACCESS)` + SEH (`__try`/`__except`) or lifter-inline MMIO read/write helpers, `IDXGIFactory2::CreateSwapChainForCoreWindow` (D3D11 FL11.0), `LoadPackagedLibrary`, and `CoreApplication::RequestRestartAsync` for title switching.
- **AppContainer Bootstrap & Logs (`uwp_bootstrap`):** `getenv()` returns `NULL` for external env vars in AppContainer; resolve `<pkg>\LocalState\` from `GetTempPathW()` (two levels up from `<pkg>\AC\Temp\`), load `LocalState\recomp-env.txt` (`{LocalState}` token expansion) via `_putenv_s()`, and redirect both `stdout` and `stderr` in append mode (`"a"`) so they do not overwrite each other's file offsets.
- **UWP SDL3 & Device Portal Limits:** Omit `SDL_INIT_HAPTIC` in `SDL_Init` under `WINAPI_FAMILY_APP`. Split >900 MiB `.iso`/`.pak` uploads into 250 MiB `.part1..N` chunks (`split_for_device_portal.py`) to avoid Xbox Device Portal HTTP 500 errors and reassemble in `LocalState` on boot (`uwp_reassemble_split_files`).

## 5. Non-Intrusive Autonomous QA & Visual Gameplay Verification
- **Mandatory launch env contract** (never omit `RECOMP_GAME_DIR` — omitting it pops a modal "missing game files" dialog on the user's desktop):
  - `RECOMP_GAME_DIR=<path>` (verify `<path>/default.xbe` exists first)
  - `RECOMP_WINDOW_BACKGROUND=1`, `RECOMP_MUTE=1`
  - Isolated `RECOMP_SAVE_DIR=<tmp>/save` and `RECOMP_USER_DIR=<tmp>/user` (unless intentionally testing `%APPDATA%\xboxrecomp`)
- **Visual gameplay QA invariant:** Never declare rendering, widescreen, controls, or FPS verified from menu-only smoke tests.
  - Capture periodic BMPs with `RECOMP_HLE_D3D8_DUMP=<prefix>` (NOT `RECOMP_HLE_D3D8_DUMP_DIR`), `RECOMP_HLE_D3D8_DUMP_EVERY_MS=<ms>`, and `RECOMP_HLE_D3D8_DUMP_KEEP_LAST=<k>`.
  - **Truncated BMP guardrail (prevents fatal 400 API errors):** Killing a capture on timeout often leaves the final `.bmp` partially written. Before calling `read_file` on any dumped image, run `Get-ChildItem <prefix>*.bmp | Select-Object Name, Length` and **never** call `read_file` on a file whose byte length is smaller than the preceding complete frames (e.g., `< 921654` bytes at 640×480); inspect the second-to-last frame instead.
  - Always inspect the final BMPs with `read_file` to confirm `RECOMP_INPUT_SEQ` actually reached live Level 1 gameplay (not stuck on Profile/Overwrite screens) and verify `swap timing` `rest of frame` < `16.6 ms`.
- **Direct Android `RecompActivity` Launch via `adb`:** Launch `org.tscollection.app/org.xboxrecomp.app.RecompActivity` (full class name, not `.RecompActivity`), passing `--es game_dir <path>` (`SetupActivity.KEY_GAME = "game_dir"`, **not** `"game"`) alongside `--es title_lib <path>`; otherwise `RecompActivity` falls back to `files/game/default.xbe`.
- **`benchmark_rp5_gate.py` Launcher Trap (`SetupActivity` Idle at `1.0 FPS`):** Launching `SetupActivity` leaves `org.tscollection.app` on the launcher screen (`1.0 FPS`). Either launch `RecompActivity` directly (`--es game_dir <path>`) or tap a title first (`python scripts/android_ui.py --click-text "TimeSplitters 2" --serial <SERIAL>`) and wait ~15s before running `scripts/benchmark_rp5_gate.py --package org.tscollection.app --duration 30`.
- **Fast Android ARM64 Incremental Rebuild & Install:** `build_apk.ps1` and `deploy_rp5.ps1` read strictly from `build\android-arm64\out\`. If you build directly in `ts2`/`tsfp` instead of running `build_android_libs.ps1`, copy all updated outputs (`ts2\libmain.so` → `out\libmain.so`, `ts2\libgame.so` → `out\libts2.so`, `tsfp\libgame.so` → `out\libtsfp.so`) and verify their timestamps match the latest commit/build before running `build_apk.ps1` and `deploy_rp5.ps1 -SkipGameSync`.
- **In-Game Per-Player Controls (Option B, No Launcher Duplication):** Keep controller presets, axis/bumper toggles, deadzone, and stick curve inside `GameMenu.java -> Controls` (toggled via `Back/Select + Start`, `L3 + R3`, or Android `Back`), persisted per title in `user/titles/<TITLE_ID>_controls.conf` with per-port `active_profile[0..3]` (`ctl_port` / `ctl_profile`, backward-compatible with legacy `active_profile=N`) and live hot-reload in `input_bindings.c`. Do **not** duplicate control pickers in `SetupActivity.java`.
  - **TS2 / TSFP Default Xbox Bindings:** `RT`=Fire, `LT`=Aim, `Y`=Reload (not `X`), `L3`=Crouch, `R3`=Aim/Zoom, `RB/Black`=Alt Fire (TS2) / Melee (TSFP), `LB/White`=Crouch (TS2) / Grenade (TSFP). Keep `spartan` mapped to `RB↔Y` (reload) + `LB↔L3` (crouch) and never alter menu `A`/`B`/Start/Back/D-Pad.
- **RP5 Live-Audio & `.d3dcap` Safety Contract:** Keep RP5 `recomp_env.txt` audio unmuted (`never` leave `RECOMP_AUDIO_GAIN=0` on the device after QA runs; reserve `RECOMP_MUTE=1` strictly for background Windows host QA). Also clear any temporary `RECOMP_STAGE_PROFILE=1` before concluding, and verify `cat /sdcard/Android/data/org.tscollection.app/files/recomp_env.txt` before sleeping the OLED.
- **TS2 Save-Safe Automated RP5 Gate Sequence (`org.tscollection.app`):** Never spam `A` (`evdev 1 304`) past `Select Profile`—the default highlight is **Create New Profile**, which trips *"A Save game of that name already exists on Xbox hard disk (Press A to Reselect / Press X Overwrite)"* (never press `X`). Navigate deterministically via `1 Player (A)` → `Controller 1 (A)` → `D-Pad Down (3 17 1)` onto **Check for Saved Profiles** → `A` → existing profile (`A`) → `Story` (`A`) → `1990 Siberia` (`A`) → difficulty (`A`) → wait for level load → `A` to skip the intro sweep into live first-person gameplay before running `scripts/benchmark_rp5_gate.py`.
- **Android APK Version Metadata (`build_apk.ps1`):** `make_apk.py` defaults to `versionCode=1` / `versionName=1.0` unless explicitly overridden. Bump `-VersionCode` (strictly monotonic) and `-VersionName` in `platforms/android/scripts/build_apk.ps1` on every release candidate, and verify with `dumpsys package org.tscollection.app | grep -E 'versionCode|versionName'` after `adb install -r`.
