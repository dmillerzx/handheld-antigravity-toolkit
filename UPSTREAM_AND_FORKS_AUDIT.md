# Upstream & Active-Fork Audit + TS2 `[D3D8-PROF]` Stage Split (2026-12-18)

---

## 1. TS2 RP5 (`<SERIAL>`) `[D3D8-PROF]` Stage Split (`RECOMP_STAGE_PROFILE=1`)

**Test Setup:** Active RP5 `recomp_env.txt` preserved (`RECOMP_RES_SCALE=2`, `RECOMP_DYN_RES=1`, `RECOMP_FRAME_INTERP=1` [off], `RECOMP_FPS_CAP=adaptive`, `libvulkan_freedreno.so`, audio unmuted) with `RECOMP_STAGE_PROFILE=1` temporarily appended and removed afterward.

### Measured Breakdown (`xboxrecomp.log`)

| Scene / Window | Draws/f | `rest of frame` | `[D3D8-PROF]` (`conv / shaders / place2d / states / rhi_draw`) | `[HLE-PROF] pb_sync` | Guest CPU + HLE Wrapper + OS |
| --- | --- | --- | --- | --- | --- |
| **Menu / Intro** (`289` frames) | `197` buffer (`0` idx) | **`9.39 ms`** (`gate wait 7.81 ms`) | **`1.48 ms`** (`0.28 / 0.29 / 0.06 / 0.12 / 0.73`) | **`0.43 ms/f`** (`247` walks/f) | **`7.48 ms`** |
| **Attract Mode** (`300` frames) | `883–884` buffer (`0` idx) | **`12.98–13.11 ms`** (`gate wait 3.41–3.58 ms`) | **`5.01–5.03 ms`** (`0.96 / 0.87 / 0.24 / 0.41 / 2.53–2.55`) | **`0.76 ms/f`** (`931` walks/f) | **`7.19–7.32 ms`** |
| **Heavy Combat (`09:26` log)** (`233–261` frames) | `799–863` (`675–746` idx + `110–124` buf) | **`18.88–21.44 ms`** (`gate wait 0.02–0.33 ms`) | *Not enabled in `09:26` run* (est. `~5.0 ms` at ~850 draws/f) | *Est. `~1.3 ms`* (`~1,570` walks/f) | **`~12.6–15.1 ms`** |

### Key Diagnostic Findings
1. **Why ~1,570 pushbuffer walks/f (~1.85 walks/draw) happen in combat:** `hle_d3d8_push_constants_sync()` (`src/hle/hle_d3d8_vertex.c:917`) is called on **every draw** (`hle_d3d8_shadow_draw` line `6571`, `hle_d3d8_shadow_draw_indexed` line `6633`) **and** at `Begin`/`End`/constant updates (`hle_d3d8.c:102,4763,6946`, `hle_d3d8_vertex.c:1318,1386,1817`). Even at `931` walks/f it only costs `0.76 ms/f` (`~1.3 ms/f` est. in combat), so pushbuffer walking itself is **not** the dominant 21 ms bottleneck.
2. **Where the 19–21 ms combat cost actually goes:**
   * **`d3d8_` host draw submission (`~5.03 ms` at ~884 draws/f):** `rhi_draw` Vulkan command recording (`2.55 ms`, ~51% of `d3d8_`), `conv` UP ring upload (`0.96 ms`), `shaders` combiner/VS lookup (`0.87 ms`), `states` (`0.41 ms`), `place2d` (`0.24 ms`).
   * **Indexed draw HLE overhead + guest combat CPU (`~12.6–15.1 ms` in combat vs `~7.2 ms` in attract mode):** Attract mode drew `884` **non-indexed** buffer draws/f in `12.98 ms`, whereas combat drew `738` **indexed** buffer draws/f (`hle_d3d8_shadow_draw_indexed`, `hle_d3d8.c:6621`) which scans indices for `min_index`/`max_index`, rebases/allocates index lists, expands vertices, and uploads both VB+IB to the UP rings on top of guest bot AI/bone/physics work.
3. **Does `RECOMP_DYN_RES` / preset change fix this?** **No.** `host present` is only `0.34–0.38 ms`, so Adreno 650 fragment fillrate is not the bottleneck. Stepping `2x` (`1280x960`) down to `1.5x` (`960x720`) or `1x` (`640x480`) does not speed up single-thread CPU draw submission (`rhi_draw` + `hle_d3d8_shadow_draw_indexed` + guest AI).

### Proposed TS2 Optimization Plan (Paused Before Editing)
1. **Eliminate per-draw `malloc`/index-scan churn in `hle_d3d8_shadow_draw_indexed`** (`hle_d3d8.c:6621`): reuse thread-local scratch buffers instead of `malloc`/`free` per draw, and cache/avoid redundant `min_index`/`max_index` scans when possible.
2. **Thread-spread / core pinning (`Pyro1992/tsfp-xbox-nx2` MIT `e17ea8b` pattern):** Keep the guest/game thread off the same big/prime core as the audio/background/kernel threads on Android ARM64 (`sched_setaffinity` / `win32_compat.c`).
3. **Reduce `rhi_draw` (`2.55 ms`) + `shaders`/`states` (`1.28 ms`) per-draw overhead** in `d3d8_device.c` / `rhi_vulkan.c` (e.g., fast-path unchanged pipeline/state bindings and batching descriptor updates).

---

## 2. Repo & Upstream Status Overview

| Repo | Local Branch / HEAD | Upstream Repo & Branch / HEAD | Latest Upstream Release | Ahead / Behind | License |
| --- | --- | --- | --- | --- | --- |
| `src_ssx3` | `main` (`af6bb1c`) | `DouglasHalse/SSX3RecompAndroid` `main` (`5b9ad68`) | `android-v0.2.7` | `+13 / -6` | `GPL-2.0` |
| `src_symphony_recomp` | `android-port-ultimate` (`75d6bae`) | `sergiomanzur/SymphonyRecomp` `android-port` (`7cfff10`) | `android-v0.11.1b` | `+41 / -3` | `none` |
| `DKR-R` | `main` (`fe757f0`) | `ThatGuyMcd/DKR-R` `main` (`4d28525`) | `Version1.0.19` | `+51 / -11` | `MIT` |
| `outrun2-decomp` | `main` (`e4fc88a`) | `r4dius/outrun2-decomp` `main` (`260995b`) | `0.9` (Switch) | `+51 / -0` | `none` |
| `Banjo-Kazooie-Recomp` | `android` (`776bb1c`) | `AurelioB/BanjoRecomp-Android` `android` (`2966e05`) | `android-v0.1.2` | `+29 / -0` | `GPL-3.0` |
| `timesplitters-collection` | `main` (`d0f06a0`) | *(local umbrella repo)* | — | — | — |
| `DirectXbox-Recomp` | `main` (`5f877c0`) | `phobos665/DirectXbox-Recomp` `main` (`5f877c0`) | `v0.7` | `0 / 0` | `GPL-3.0` |

---

## 3. Ranked Upstream & Active-Fork Findings

### Safe / High-Value Merges
1. **`src_ssx3` (`DouglasHalse/SSX3RecompAndroid`, `GPL-2.0`, 6 commits behind):**
   * `fcc49cd` (`RECOMP_SWM_EXACT` NV2A interrupt W1C model — cleaner synchronization, keeps `RECOMP_SWM_EXACT=0` fallback).
   * `f689b00` (widescreen modal-screen list predicate — eliminates 0.6s lodge-prompt flicker).
   * `5b9ad68` (station naming from track table).
   * *Note:* Docs commits (`25152ab`, `a5404e9`, `b296a0f`) are zero-risk.
2. **`DirectXbox-Recomp` fork `sorin-c/DirectXbox-Recomp` (`GPL-3.0`, `+79 / -2` vs `phobos665`):**
   * `0563478` / `c867e2c` (`feat/hud-edge-pinning`: general D3D 4:3 margin edge-pinning test — complements/generalizes our Patch `0018`).
   * `2c2b313` (`fix/texcoord-index-not-above-stage`: prevents invalid fixed-function texcoord reads — check against TSFP effects).
   * `c79a51c` (`feat/texture-sharpness-off-and-levels`: `0` leaves title's native filtering, `1/2/4/8/16` AF levels).
   * `9c39c5d` (`feat/bumpers-as-triggers`: LB/RB trigger remapping) and `6a8b561` (`fix/mmio-shared-decoder-fallback`).

### Selective Cherry-Picks
1. **`Pyro1992/tsfp-xbox-nx2` (`MIT`, pushed `2026-12-14`):**
   * `e17ea8b` (`Switch 2: spread threads over all six application cores` in `win32_compat.c` — clean core-mask spreading pattern adaptable to Android ARM64 big.LITTLE).
   * `c1ab250` (`smooth movies at high render scales`) and `930116f` (`dynamic resolution, 120 Hz + VRR`).
2. **`Zumoly/tsfp-xbox-nx` (`MIT`, pushed `2026-12-09`):**
   * `98db35c` (`Preserve vertex clipping near the camera plane`) and `27514d7` (`Support four controllers in local split screen`).
3. **`src_symphony_recomp` (`sergiomanzur/SymphonyRecomp` `origin/android-port`, `3` commits behind):**
   * `cf5f3d0` + `7cfff10` (`Fix room-fill resources` + `Report how many room fills were loaded`). Cherry-pick **only** those two; skip `fcc2c61` (`Beta 0.11.1` version bump).
4. **`outrun2-decomp` fork `kristenadd/outrun2-decomp` (`+56 / -3`, iOS/visionOS):**
   * `3c5528e` (`Controller vibration (C2C Xbox CalcVibrationValues)` — useful reference if we add Android controller rumble later).

### Monitor / Defer
* **`DKR-R` (`ThatGuyMcd/DKR-R` `Version1.0.19`, `MIT`, 11 commits behind):** Brings official lobbies, Rollback improvements, software rendering, `render_frame_gate.py`, and Track Lab `0.2.1` — **defer** until ready for a dedicated conflict-resolution merge (see Section 4).
* **`lmplied/TSFPRecomp` (`GPL-3.0`) & `TheDoffman/timesplitters-future-perfect-pc` (`GPL-3.0`):** Reference for PC mouse-aim / launcher UX / community online relay; neither has a native Android port.
* **`nemonicicon/ts3FPrecomp` (`GPL-3.0`):** `b15d2d7` (`oFog` fallback when VP doesn't write `oFog`) + `89f4047` (DSound 3D voice distance) — keep as targeted references for TSFP visual/audio fixes.
* **`d-b-c-e/outrun2-decomp` (`+732 / -3`):** Heavy desktop Tweaks-parity + readback/sun-effect research branch; monitor only.

### Skip / Conflicts
* **`AntonyNaraku/SSX3RecompAndroid`**, **`donkeyhigh/DKR-R`**, **`ryanneezy/outrun2-decomp`**, **`fco96/BanjoRecomp-Android`**, **`Rival/BanjoRecomp-Android`**, **`Sellot4pe/DirectXbox-Recomp`**, **`Joshspeakman/DirectXbox-Recomp`**: `0` commits ahead of their upstreams.
* **`n64hub/DKR-R-web`**: WebAssembly/browser target (`N64Recomp-browser`), not relevant to Android.
* **`bechapm/DirectXbox-Recomp-D3D9`**: D3D9 Windows backend experiment, not relevant to Android Vulkan.

---

## 4. Conflict & Regression Risk Assessment

| Repo | Overlapping Upstream / Fork Files | Local Invariants to Protect |
| --- | --- | --- |
| **`DKR-R`** | `DkrActivity.java`, `android_platform.{cpp,hpp}`, `rt64_renderer.{cpp,hpp}`, `AndroidPlatform.cmake`, `packaging/android/app/build.gradle` all changed in `v1.0.19` | Keep `versionCode > 1080040` (`1080041`+), `water_ray_queries` Adreno 8xx guard, `ApplicationExitInfo` crash dialog, and explicit 16 KB `add_link_options` ordering above SDL2. |
| **`src_ssx3`** | `src/ssx3_overrides.c`, `src/main.c`, `third_party/xboxrecomp` (NO overlap with `src/vk/vkr.c`) | Keep our `vkr.c` Adreno 650 VSH SPIR-V JIT, pipeline cache, UBO/stencil dedup, `VKR_FRAMES=3`, and `verify_android_invariants.py`. |
| **`outrun2-decomp`** | `upstream/main` is `+0` behind (`51` ahead) | Protect `requests_stage_script_4829d0()` live `0x7d3188u` `cid` fix & `headline_4fcd40()` lightbulb scale fix (`v1.1.5-preview`). |
| **`Banjo-Kazooie-Recomp`** | `upstream/android` is `+0` behind (`29` ahead) | Protect `is_adreno_8xx_unsupported_soc()`, `-Wl,-z,max-page-size=16384`, `BanjoSDLActivity.java` `ApplicationExitInfo` dialog, `versionCode >= 109`. |
| **`timesplitters-collection`** | `sorin-c` `hud-edge-pinning` & `texcoord` overlap `d3d8_device.c` / `d3d8_shaders.c` | Protect Patch `0018`, `SetupActivity.java` settings UI, and `RECOMP_AUDIO_GAIN=0` unmuted safeguard. |
