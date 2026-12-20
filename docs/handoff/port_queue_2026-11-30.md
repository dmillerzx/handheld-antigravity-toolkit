# Port Work Queue (2026-11-30)

## 1. SOTN (`SymphonyRecomp-Ultimate-Android`)

- **Issue #3 — Doppelganger10 (`bo4`) Boss Room**:
  - `v0.14.5` fixed the `v0.14.4` startup crash (`UnsatisfiedLinkError`), confirmed by `are-gar`.
  - New `sotn.log` from `are-gar` shows the exact remaining cause:
    `[Dispatcher] Skipping on-demand load of 'bo4' at 0x801B8E6C to prevent clobbering active overlay` (after `no1` Outer Wall is loaded).
  - Fix: allow stage-to-boss overlay transition (`no1` -> `bo4`) in the runtime dispatcher rather than skipping `bo4` on-demand load, rebuild clean (`obj/` + `bin/` cleared), smoke-test on RP5, release `v0.14.6`, and comment on Issue #3.
- **Issue #4 — Crash on startup since update (`v0.14.4`)**:
  - Reply pointing to `v0.14.5` (or `v0.14.6` once shipped) and close once confirmed.

## 2. OutRun2 (`outrun2-decomp`)

- **Issue #4 — Countdown & Race Lag on Android 11 / Vulkan 1.1 (`DChng2026`)**:
  - Still reproduces on `v1.0.12-preview` on Android 11 / Vulkan 1.1.
  - Profile `prepare_native` fallback conditions and Vulkan 1.1 / Adreno 650 pipeline/sync/allocation paths during 3-2-1 countdown & race.
- **Issue #7 — Onscreen Touch Controls (cherry-pick from `trEEgEcko/Outrun2006`)**:
  - Reference: `trEEgEcko/Outrun2006` (`.github/workflows/outrun2006-patch.zip`):
    - `TouchOverlay.java` (485 lines, auto-hides when a physical gamepad is connected via `InputManager.InputDeviceListener`; steer, gas/brake, gear, start/coin/view/power + menu swipe/tap).
    - `OutRunActivity.java` (`nativeSetTouch(long mask)` + Back / long-press Select quit prompt).
    - `android/source/main.cpp` (`Java_org_outrun2_c2c_OutRunActivity_nativeSetTouch` + `g_touch_state`).
  - Integration checklist:
    - Merge cleanly on top of `v1.0.12` (preserve `native_pc_input_set_pad_name`, `.github/workflows/android.yml`, and existing `mipmap-*` icons).
    - Verify `InputDevice` filtering on RP5 (must stay hidden) and touch-only devices (must not falsely detect virtual/sensor devices as gamepads).
    - Verify/replace `drawable-nodpi` button PNGs if needed.
