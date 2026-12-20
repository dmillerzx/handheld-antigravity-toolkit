# DirectXbox-Recomp Rendering, Performance & Build Reference

## 1. NV2A Rendering & Widescreen Patterns
- **Xbox `Clear()` per-channel write mask (`0xF0` bits):** Xbox `D3DCLEAR_TARGET_A (0x80)` / `R/G/B (0x10/0x20/0x40)` clears only specific channels (used for frosted-glass UI modals). `xbox_clear_flags_to_host()` must preserve `(flags & 0xF0u)` and route partial masks (`color_mask != 0xFu`) through `d3d8_clear_rects()` with a 16-entry blend-state table (`write_mask` `0..15`), never `rhi_clear_color()`.
- **Native 16:9 titles laying out own 2D (`NATIVE OWN_2D`):** If a native-16:9 title already draws fullscreen color-grading/UI quads at 16:9, declare `recomp_title_widescreen(NATIVE OWN_2D)` so `d3d8_device.c` (`set_squeeze` / `d3d8_SetTwoDSqueeze`) does not squeeze 2D passes into 4:3 with sidebars and vertical seams.
- **Split-title Android builds (`libmain.so` + per-title `.so`):** Shared engine libraries bake the build title's compile-time widescreen flags. Call `recomp_widescreen_set_title_profile(mode, own_2d, proj_reg)` from each title's startup wrapper so `libts2.so` (`HOR_PLUS`) and `libtsfp.so` (`NATIVE OWN_2D`) do not inherit the wrong profile.
- **Live slot vertex-shader synchronization (`hle_d3d8.c`):** Titles using `SelectVertexShaderDirect` + `LoadVertexShaderProgram` (or `SelectVertexShader(0, slot)`) can reload a slot while it is already bound. Track `slot_address` on `struct shadow_program` and re-sync `host_SetVertexShader` + `shadow_read_declaration` in `D3DDevice_LoadVertexShaderProgram` and `D3DDevice_SelectVertexShader` when `handle == 0`, eliminating `reads vN, which its declaration does not feed` mismatches.
- **Combiner vs. fixed-function isolation:** If geometry is intact but shaded flat/untextured, replay a `.d3dcap` with `--no-combiners` to immediately distinguish NV2A combiner/texture-stage state bugs from vertex/texture upload bugs.
- **Vertex-program `oFog` with `FOGENABLE=FALSE`:** Titles like TSFP compute per-vertex fog in `oFog` while disabling `D3DRS_FOGENABLE`. Preserve `fog_enable=1` in `d3d8_combiners.c` when a vertex program is active (`program != 0`) so `oFog` is not overridden to `1.0`.
- **Preserve `alpha_only` RGB=`1.0` for `D3DFMT_A8` / `LIN_A8`:** Xbox NV2A `A8` expects white RGB `(1, 1, 1, A)` in `d3d8_combiners.c` and `d3d8_shaders.c` (matching Vulkan's `(0, 0, 0, A)` view swizzle override). Removing `alpha_only` RGB=`1.0` turns A8 bitmap fonts and UI schematics (e.g., TSFP menu text & background holograms) solid black. When caching/skipping combiner constant uploads via dirty bits (`g_cb_dirty`), verify both `dev_SetRenderState` and `dev_SetTexture` mark CB dirty so `alpha_only[]` and `tex_scale[]` never go stale.

## 2. `d3d8_replay.exe` Fast Visual Triage
Binary: `build/pc-runtime/src/replay/Release/d3d8_replay.exe` (set an empty temp `RECOMP_USER_DIR` so shader cache does not suppress dumps):
- Inspect draw list & vertex declarations:
  `d3d8_replay.exe <cap.d3dcap> --list-draws --out <prefix> 2> <err>`
- Bisect frame up to draw `N` or bypass NV2A combiners:
  `d3d8_replay.exe <cap.d3dcap> --draws <N> [--no-combiners] --out <prefix>`
- Test widescreen 2D placement without rebuilding:
  `RECOMP_WIDESCREEN=1 RECOMP_RES_SCALE=2 d3d8_replay.exe <cap.d3dcap> --place all=stretch --present --out <prefix>`
- Dump translated vertex/pixel shader HLSL or visualize registers:
  `RECOMP_D3D8_VS_DUMP=1`, `RECOMP_D3D8_PS_DUMP=50` (`<n>` is shader count, not a boolean), `RECOMP_D3D8_PS_SHOW=v0|t0|r0|foga|fogon|tc0` (compare `r0` vs `foga`/`fogon` to spot final-combiner fog overrides)
- **PowerShell 5.1 note:** `2> file.err` in Windows PowerShell 5.1 writes UTF-16LE with BOM; decode with `utf-16` if parsing from Python.

## 3. Hybrid dGPU, Config Sync & Frame-Pacing Telemetry
- **dGPU selection on hybrid laptops:** Sort hardware DXGI adapters by `DedicatedVideoMemory` in `rhi_d3d11.c` and export `NvOptimusEnablement = 1` and `AmdPowerXpressRequestHighPerformance = 1` in title `main_wrap.c` so Intel UHD iGPUs are not chosen over discrete GPUs.
- **Supersampling bounds:** Keep Hub `resolution_scale` cycles in `1x–4x` (default `2x` / `960p`); `8x` (`5120x3840`) exhausts 4 GB VRAM and drops below 30 FPS.
- **Canonical config sync:** Sync Hub settings directly into `%APPDATA%\xboxrecomp\titles\<HEX>.conf` (merging keys, never clobbering unrelated settings) rather than overriding `RECOMP_USER_DIR`, which would hide `input_bindings.json` and `shadercache/`.
- **Profiling (`RECOMP_SAMPLE=1000`):** Set `RECOMP_SAMPLE_START=<sec>` past menus/cutscenes into active gameplay, and check `swap timing` (`rest of frame` < `16.6 ms` for 60 FPS) alongside guest vblank spin-waits vs. HLE (`hle_CDevice_KickOff`, `hle_d3d8_push_constants_sync`).
- **Low-Latency Controls & Async Cache:** `input_bindings.c` uses 2D radial deadzones (`RECOMP_RADIAL_DEADZONE=0` fallback), configurable stick curve (`RECOMP_STICK_CURVE`, default `1.25`), 4 ms unsmoothed mouse look (`RECOMP_MOUSE_RAW=1`), and `mouse:wheel_up`/`wheel_down` (40 ms pulse). `rhi_d3d11.c` sets `IDXGIDevice1::SetMaximumFrameLatency(1)` (`RECOMP_MAX_FRAME_LATENCY` override), and `rhi_shader_cache.c` writes shader/pipeline caches asynchronously on a background thread.

## 4. Sequential Title Builds & Submodule Patch Hygiene
- **Never run two title CMake builds concurrently:** `prebuilt_engine.cmake`'s `xboxrecomp_engine_refresh` writes to shared `build/pc-runtime` PDBs and fails with `C1041`/`C1090`. Always build `build/pc-runtime --config Release` first, then `build/<title1>` and `build/<title2>` sequentially.
- **Clean incremental patches:** Export submodule diffs in UTF-8 without BOM using Python `Path.write_bytes(...)` (not PowerShell `Out-File`), keep each patch scoped cleanly without duplicating earlier hunks on shared files, and verify with `powershell -ExecutionPolicy Bypass -File scripts\apply_patches.ps1 -Check`. For stacked patches touching already-patched files, apply prerequisite patches in a temporary detached `git worktree`, copy the modified files, and `git diff` against that base.

### Android Split-Title ARM64 Compiler & TLS Guardrails
- **Never apply `tls_model("initial-exec")` on Android split-`.so` modules:** Android Bionic `dlopen()` rejects `R_AARCH64_TLS_TPREL64` (`using IE access model`) inside dynamically loaded `libmain.so` / `libgame.so` even when `PT_TLS` is small (`~3.6 KB`). Shrink large thread-local buffers via heap fallback (`kernel_bridge` path buffers, `s_jmp` tables) instead of forcing `initial-exec`.
- **Verify CMake flag regexes against emitted `build.ninja` & ELF binaries:** `lifted_code.cmake` must match `/(src/)?recomp/gen/[^/]+\\.c$` (not only `/src/recomp/gen/...`, which silently misses `build/<title>/recomp_root/recomp/gen/`) and `cmake/android.cmake` should apply `-fno-stack-protector -mcpu=cortex-a77` to Android engine static targets too. After changing Android CMake flags, check `build/android-arm64/<title>/build.ninja` `FLAGS` and run `llvm-nm -D --undefined-only <libgame.so>` to confirm zero `__stack_chk_fail` imports.
