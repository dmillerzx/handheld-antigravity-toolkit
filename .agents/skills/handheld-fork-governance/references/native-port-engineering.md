# Vulkan Scissor, Icons, Frame Pacing, Memory & Haptics

## 6. Native Android App Launcher Icon & Adaptive Mipmap Suite Standard

Every native Android port repository must include a complete suite of launcher icons to ensure professional presentation in Android system launchers, ES-DE, and Daijisho:

1. **Standard & Round Mipmap Icons** (`android/app/src/main/res/`):
   - `mipmap-mdpi/`: 48x48 (`ic_launcher.png`, `ic_launcher_round.png`)
   - `mipmap-hdpi/`: 72x72
   - `mipmap-xhdpi/`: 96x96
   - `mipmap-xxhdpi/`: 144x144
   - `mipmap-xxxhdpi/`: 192x192
2. **Adaptive Icons (API 26+)**:
   - `mipmap-anydpi-v26/ic_launcher.xml` and `ic_launcher_round.xml` referencing `@color/ic_launcher_background` and `@mipmap/ic_launcher_foreground`.
   - Foreground assets generated with safe-zone inset (~72% inner canvas).
   - Background color defined in `res/values/colors.xml`.
3. **Store / Repository Icon**: `docs/assets/icon.png` (512x512).
4. **Manifest Registration**: `AndroidManifest.xml` must explicitly declare `android:icon="@mipmap/ic_launcher"` and `android:roundIcon="@mipmap/ic_launcher_round"`.

---

## 7. Handheld Simulation Frame Pacing & FIFO Present Implementation

On Android handhelds running native ports, unthrottled presentation causes physics simulation loops to run at hundreds or thousands of frames per second. Implement microsecond frame pacing in the main render/presenter loop:

```cpp
bool draw() override {
    using clock = std::chrono::steady_clock;
    static auto target_time = clock::now();
    const auto now = clock::now();
    if (now < target_time) {
        std::this_thread::sleep_for(target_time - now);
    }
    // Advance target by 16,666,667 nanoseconds (60.00 Hz)
    target_time = std::max(clock::now(), target_time + std::chrono::nanoseconds(16666667));

    return ps5_renderer_draw(renderer_);
}
```

---

## 8. Decompilation Guest Virtual Memory Mapping, ChrSet Indexing & Logging

1. **Explicit Memory Mapping**: Map all guest data tables (racer records, string blobs, AI structures) into virtual guest memory before dispatching execution blocks.
2. **Diagnostic Fault Logging**: Catch blocks for guest memory unmapped exceptions must log exact addresses to Android logcat:
   ```cpp
   catch(const PcRaceUnmapped& x) {
       *soft_fault = x.address;
       __android_log_print(ANDROID_LOG_ERROR, "PortDecomp", "run_end soft_fault PcRaceUnmapped at %08X: %s", x.address, x.what());
   }
   ```
3. **Empty String Pointer Fallback**: Check both pointer validity and string content byte:
   ```cpp
   const std::uint32_t name_str = (name && m.mapped(name, 1) && m.u8(name)) ? name : kDefaultPlayerStr;
   ```
4. **ChrSet Table Slots vs Model Asset IDs**: Distinguish between character definition slot indices (e.g. slots `0..12`) and raw model asset resource IDs (e.g. `197..199`). Passing asset IDs to slot lookup tables causes out-of-bounds reads and infinite asset initialization hangs.
5. **Adjacent Static Struct Extent Clamping Across All Runtime Contexts**:
   - When host wrapper arrays pad or oversize an original PC static struct whose neighbors immediately follow in guest memory (e.g., `camera_79fe10` at `0x79fe10` with PC extent `0x3d0` bytes immediately followed by `ROB01..ROB08` works at `0x7a01e0`), clamp the preceding buffer strictly to its PC extent (`WorkBase - 0x79fe10 = 0x3d0`) and map every adjacent struct (`PcRaceRobotState::WorkBase`) consistently across **all** module runtimes (`race_robots_runtime`, `race_traffic_runtime`, `race_end_runtime`), not just the primary gameplay runtime. Otherwise, tail writes into the next struct silently corrupt the padded buffer or fault past the end (e.g., `mode 24` ending `id == 6` faulting at `0x7a0274`).
6. **Full `.bss` Table Extents & Cross-Runtime `call(0x...)` Service Parity**:
   - Never size hand-mapped guest `.bss` arrays (`Cells[]` in `native_race_requests_map()`) to small placeholder extents (e.g., `0x1a0` holding only 8 records when dense retail scripts spawn 137–250 entries up to the next adjacent symbol); map the full `.bss` extent up to the neighboring symbol and clamp writer loops strictly to capacity.
   - When fixing runtime latches (`TrafficUnported` / `t.latched`), audit every `call(0x...)` across the module's translated source files against its active `Run::operator()` dispatcher and `bulk_pure_callees()` so shared helpers already ported in a sibling runtime (e.g., `0x43f370u` in `race_ghosts_runtime.cpp` omitted from `race_traffic_runtime.cpp`) cannot silently wedge rare mission types.
7. **Split Guest Global Synchronization**:
   - When a single PC global is mirrored across multiple host structs (e.g., `0x836374` split between `start_mode.selection_active_836374` and `mission.manager.selection_836374`), update every mirror at all frontend transition sites and sync them immediately before the consuming tick (`mission_manager_control_496a30`) so a stale zeroed copy cannot silently skip mission/AI loops.
8. **Balanced Display Push/Pop & Unconditional Matrix Unwind**:
   - In display callbacks that push matrix, LOD, or render-queue modes (`409F30` / `4044A0` / `4052B0`), never early-`return` past the matching pop/flush calls (`4052C0` / `4044C0` / `40A010`)—use `continue`/`break` so state always balances—and unconditionally unwind `while (matrices.depth > depth) pc_matrix_pop(matrices);` after display dispatch (not only inside error paths).

---

## 9. Handheld Haptic Lifecycle & Universal Teardown Implementation

When implementing or porting force feedback or tactile rumble to Android handhelds:

1. **Active Non-Paused Guard in Presentation Loop**:
   Always combine gameplay mode checks with real-time in-game pause flags:
   ```cpp
   const bool paused = (context.event_function36.title_pause_flag_95b214 != 0u ||
                        context.event_function36.title_pause_flag_7d2614 != 0u);
   const bool in_active_game = (mode == 16u || mode == 18u) && !paused;

   if (in_active_game) {
       trigger_android_haptics(vib.left, vib.right);
   } else {
       trigger_android_haptics(0.0f, 0.0f);
   }
   ```

2. **Universal Haptic Stop Across All Devices**:
   When stopping haptics (`device_id == -1` or `999999`), iterate through all registered haptic handles:
   ```java
   public void stop(int device_id) {
       if (device_id == 999999 || device_id == -1) {
           for (SDLHaptic haptic : mHaptics) {
               if (haptic != null && haptic.vib != null) {
                   try { haptic.vib.cancel(); } catch (Throwable t) {}
               }
           }
           return;
       }
       SDLHaptic haptic = getHaptic(device_id);
       if (haptic != null && haptic.vib != null) {
           try { haptic.vib.cancel(); } catch (Throwable t) {}
       }
   }
   ```

3. **Activity Lifecycle Hooks**:
   Explicitly invoke `hapticStop(-1)` inside `SDLActivity.onPause()` and `onDestroy()` to prevent orphan background vibration when suspending the console.

4. **Android 12–15 (`targetSdk 36`) Manifest & Device-Motor Fallback**:
   - Declare `<uses-permission android:name="android.permission.VIBRATE" />` in `AndroidManifest.xml` (omitting it silently drops or throws on `Vibrator.vibrate` under modern `targetSdk`).
   - Stock SDL2 `SDLControllerManager.java` polls only deprecated `InputDevice.getVibrator()` / `VIBRATOR_SERVICE` (no Android 12+ API 31 `VibratorManager`), and frontends such as `RecompFrontend` (`input_state.cpp`) permanently latch `rumble_failed = true` when `SDL_JoystickRumble` fails on built-in handheld gamepads that expose no controller vibrator. Always provide an explicit `VibratorManager` / `VIBRATOR_SERVICE` device-motor fallback bridge alongside SDL gamepad rumble.
   - Strip stock SDL2's `Log.d("SDL", "Rtest: Vibe ...")` logcat spam in `SDLHapticHandler_API26.run()` and wrap `vibrate()`/`cancel()` in `try/catch (Exception)` so OEM vibrator HAL quirks never throw uncaught JNI exceptions.
   - In 60 Hz rumble update loops (`recompinput::update_rumble`), drive `"VIBRATOR_SERVICE"` via `SDL_HapticRumblePlay` only when no external controller succeeded via `SDL_JoystickRumble` (preventing double-vibration on BT/USB gamepads), throttle updates to significant strength deltas or `>= 120 ms` intervals with a bounded `250 ms` pulse duration, and stop on `0` transitions + `onPause()`/`onDestroy()` `stopAllHaptics()`.

---

## 10. .NET Android Release Builds & Recompiled ROM-Hack Verification

1. **Multi-RID Release APK Builds (`net10.0-android`)**:
   - In projects declaring multiple `<RuntimeIdentifiers>` (e.g., `android-arm64;android-x64`), passing `-r android-arm64` or `-p:RuntimeIdentifier=android-arm64` to `dotnet build` can strip `n_1onCreate` from `libxamarin-app.so`, causing startup crashes (`java.lang.UnsatisfiedLinkError: No implementation found for void ...MainActivity.n_onCreate(android.os.Bundle)`).
   - Incremental `dotnet build -c Release` after `.csproj` trim/AOT edits or C# changes can also desync JNI typemaps.
   - Always run `dotnet restore`, `dotnet clean -c Release`, and `dotnet publish <Project>.csproj -c Release -p:AndroidPackageFormat=apk` **without `-r`**, targeting `bin/Release/net10.0-android/publish/*-Signed.apk`.
2. **ROM-Hack Funcmaps, Signature Detection & Vanilla Patch Pruning**:
   - When upgrading a static recompilation to a new ROM-hack version (e.g., SOTN Ultimate v1.4 -> v1.5), rebuild `funcmap/*.json` strictly at real `.text` boundaries (`jr ra` `0x03E00008`, external tail `j`, stack prologues `addiu sp,-N`, `.text` `jal`, or protected symbols), absorbing interior jump-table stubs and stripping `>= last_jr` data entries so there are `0` overlaps and `0` unresolved cross-overlay calls.
   - Audit hardcoded preset/signature detection (`RandoPatch.DetectPreset` checking Vanilla `SEL.BIN` `0x801A78B4` `"Inpu"` vs Ultimate v1.5 `0x801B0214`) and prune conflicting Vanilla `mode=REPLACE` patches in `SoTN_*.json` before regenerating `generated/*.cs`.
   - Never trust inherited vanilla symbol names (`RenderTilemap`, `CamCol`, `SetNextRoomToLoad`, `InitFade`, `AllocPrimitives`); inspect prologues, memory constants, and callees in `generated/*.cs` before attaching `PreHook`/`PostHook`.
   - Verify global struct base addresses (`Game.StatusAddr` shifted `+0x14` from Vanilla `0x80097964u` to `0x80097978u` in SOTN Ultimate), weapon/stage overlay funcmaps (`w0_000`/`w1_000` shifted `+0x20` for Gladius `DestroyEntity` `0x8017B0F4` / `EntityWeaponAttack` `0x8017B494`), and QoL hook targets (`DoubleXp` -> `func_800FCC74`, `HighDropRate` -> `func_800FE2D0` + `0x8003C87Cu`) directly against `generated/*.cs` so cheats, stats, weapons, and QoL toggles do not silently target stale Vanilla addresses.

---

## 11. Vulkan Non-Negative Scissor Clamping (`VUID-vkCmdSetScissor-x-00595` / `00596`)

1. **Failure Mode**: Widescreen HUD passes (`Projection::Type::Orthographic` with `useWideViewport = true`) can emit negative left/top `RenderRect` coordinates (e.g., `-106`). Passing negative `VkOffset2D.x`/`y` to `vkCmdSetScissor` causes Qualcomm Adreno Vulkan drivers to silently discard all 3D/billboard HUD triangle draws (`balloon.icon`, `banana.icon.spin`, `weapon.display`, `minimap`) while 2D `G_TEXRECT` elements (`Projection::Type::Rectangle`) still render.
2. **Fix**: Clamp `VkRect2D.offset` to `>= 0` and adjust `extent` (`std::max<int32_t>(0, right - clampedLeft)`) in `VulkanCommandList::setScissors` (staged via `patches/android/vulkan-pipeline-failure.patch`), and keep `patches/manifest.json` SHA-256 synchronized.

---

## 12. RT64 Mobile TBDR 60 FPS Pacing (`idleWorkActive` & `renderToRAM`)

1. **Disable `IdleCS` Keep-Awake on Android**: `RT64` `idleWorkActive = true` submits `IdleCS` compute dispatches + `wait()` every 1 ms on the `RT64 Idle` thread, stealing GPU queue/fence time (~38% wall time on Adreno 650). Force `application.userConfig.idleWorkActive = false` under `#if defined(__ANDROID__)` in both `ApplyConfig` and `update_screen`.
2. **Disable Per-Frame RDRAM Readback on Android**: `framebuffer.renderToRAM = true` forces 2 GPU-to-RDRAM color/depth readbacks per frame (`full-sync` ~22.5 ms on Adreno 650). Call `state->setRenderToRAM(0)` under `#if defined(__ANDROID__)` in `F3DDKRRT64Bridge::process()` to eliminate the readback fence (`full-sync` ~3.4 ms).

---

## 13. Persistent User-Accessible Boot & Crash Logging + Interactive Setup Recovery

1. **User-Readable Log Path**: Community testers without `adb` cannot capture `logcat` / `stderr` on boot crashes. Tee `stdout`/`stderr` (both native pipes in C++/SDL2 and .NET `Console.Out`/`Console.Error` + unhandled exception hooks) with unbuffered/auto-flush writes directly to `GetExternalFilesDir(null)` (`Android/data/<package>/files/<app>.log`).
2. **No Silent Native Exits or Abrupt Settings Jumps**: Never silently `return <nonzero>`, `std::exit()`, or let C++ exceptions escape `SDL_main` / `MainActivity.OnRun()` when permissions, assets, or first-launch caches are missing (`SDLMain` immediately calls `SDLActivity.finish()`, looking like an instant crash).
   - Wrap native startup in a retry loop with top-level `try/catch` and call a native Android `AlertDialog` offering **Choose Folder** (`ACTION_OPEN_DOCUMENT_TREE` persisted to `<ext>/game_path.txt`), **All Files Access** (guarded with nested `try/catch` + `onResume`/`onActivityResult` return handling), **Retry**, and **Exit** (unblocking any waiting `SDLThread` lock inside `onDestroy()` before `super.onDestroy()`).
   - Wire first-launch cache/asset preparation (`exe_setup_prepare` / `SetupDisplay`) ahead of runtime context creation, and match authentic retail asset folders in addition to pre-generated cache files.

---

## 14. Android Vulkan Swapchain & Vertex Attribute Hardening

1. **Swapchain Capability Clamping (`setup_display` & `recreate_swapchain`)**:
   - Clamp `imageExtent` non-zero against `[caps.minImageExtent, caps.maxImageExtent]`, falling back to valid window dimensions whenever `caps.currentExtent` is `0` or `0xFFFFFFFF` during Settings resume/transitions.
   - Mask `imageUsage` (`VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | (caps.supportedUsageFlags & VK_IMAGE_USAGE_TRANSFER_DST_BIT)`) and select `compositeAlpha` dynamically from `caps.supportedCompositeAlpha`.
2. **Vertex Buffer Format Guard**:
   - Query `vkGetPhysicalDeviceFormatProperties` for `VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT` on optional vertex attribute formats (e.g. `VK_FORMAT_R8G8B8A8_USCALED`) and fall back cleanly to CPU vertex translation when unsupported on mobile Adreno/Mali drivers.

---

## 15. Android SAF Folder Picker, RecompUI Message Box & Clean-Install Testing

1. **Dual SAF Picker (`Choose File(s)` + `Choose Folder`)**:
   - On Android 11-13+, `ACTION_OPEN_DOCUMENT` can temporarily hide newly copied files in `Downloads/` until the media scanner indexes them, and multi-file disc sets (`.cue` + `.bin` tracks) are error-prone to pick individually.
   - Always provide an **`ACTION_OPEN_DOCUMENT_TREE` ("Choose folder")** option alongside single/multi-file picking when updating or creating Android port setup flows, scanning the chosen tree for the expected ROM/disc/asset files.
2. **RecompUI `message_box` Android Wiring**:
   - Upstream `recompui::message_box` is a `printf`-only stub on non-Windows/macOS/Linux targets. Wire `#ifdef __ANDROID__` to `SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, ...)` so invalid ROMs or startup errors never fail silently.
3. **Side-by-Side Clean-Install Verification (`.test`)**:
   - Support an optional Gradle/MSBuild `applicationIdSuffix` (e.g., `.test`) plus an isolated-test marker/Intent extra so clean-install onboarding (no storage permissions, no game files, invalid file, valid SAF import into gameplay) can be verified on the RP5 without touching daily-driver installs or MicroSD ROMs.
   - On `.NET 10 Android` (`net10.0-android`), clean `obj`/`bin` and pass `-p:AndroidEnableMarshalMethods=false` on Release APK publishes when switching `TestSuffix` to avoid `UnsatisfiedLinkError` on `mono.android.TypeManager.n_activate`.

---

## 16. Device Aspect-Ratio Auto-Detection & 4:3 Swapchain Fitting

1. **Auto-Detect Default Aspect (`AutoDevice`)**:
   - Compute `device_aspect = max(draw_w, draw_h) / min(draw_w, draw_h)` on launch and default to widescreen when `device_aspect >= 1.55f` (`16:9` RP5, `16:10`, `20:9` phones) and `4:3` when `< 1.55f` (e.g., Retroid Nova), while exposing an in-game `Aspect` override persisted to `options.ini` / settings.
2. **Swapchain-Aware Composition (`output_aspect()`)**:
   - Never draw a `4:3` pillarboxed rect (`ox=240, ow=1440` inside `1920x1080`) unconditionally onto a `4:3` swapchain, which squishes the image horizontally. Query the swapchain's `output_aspect()` so `4:3` content fills `4:3` displays edge-to-edge and `16:9` content letterboxes cleanly on `4:3`, leaving `16:9` RP5 presentation unchanged.

---

## 17. Procedural UI Prompt Overrides & 16 KB ELF Alignment

1. **Never Document Modded-Folder Assets as Built-In**:
   - Before documenting console button prompt icons in `README.md`, verify stock retail installs; if stock PC assets ship keyboard prompts (`Enter`, `Esc`, `F1`), generate procedural RGBA8 badges in C++ (`#if defined(OR2_ANDROID)`) and intercept the bottom-bar button tokens so stock installs display ABXY icons with zero copyrighted assets bundled.
   - **Top-Down DDS V-Flip Cancellation & SSAA Badges**: `image_42a0a0` flips V by default (`flags ^ 2u`) for bottom-up retail `XST` textures. When submitting top-down procedural DDS textures, pass `8u | 2u` in record flags `+0x34` so asymmetric glyphs (`A`, `Y`) and 3D dome shading render upright. Generate badges at `128x128` with 4x4 supersampling and analytical vector-SDF glyphs rather than `32x32` 1-bit pixel bitmaps.
2. **16 KB ELF Page-Size Alignment**:
   - In Android NDK builds using NDK `< r28`, add `-Wl,-z,max-page-size=16384` to `target_link_options` in `CMakeLists.txt` for Android 15+ compatibility.

---

## 18. End-to-End Controller-to-UI Regression Testing (No Bypassed Input Flags)

1. **Never Bypass Platform Input Mappers in UI Tests**:
   - Do not rely solely on unit tests that toggle internal frontend flags directly (`colour_held_4536c0 = true`, `buttons.device_held = ...`, `feature_mask = ...`) as proof that controller UI features work.
   - Pair controller/menu tests with an end-to-end regression test (such as `test_pad_ui_regression`) that injects raw hardware button snapshots (`PadSnapshot`, `PadSample`) through **every production input mapper** (`map_pad`, `DualSenseInput::update`) into the real native screen controller (`native_car_select_virtual`, `native_music_virtual`) and verifies state mutations (e.g., `device_held & 0x10`, car colour index, preview byte `car_799d18[0x12]`, one-shot hold debounce, and unlock-gated actions).
2. **Verify Multi-Preset & Late-Stage Mode Paths Explicitly**:
   - When debugging or regressing mode/ending hangs across multi-preset ports (e.g., `OutRun2` vs `OutRun2SP`), ensure automated scripts explicitly switch presets/variants after intro timers settle (e.g., pressing `X` on `fn5` after the reveal finishes, waiting for `busy=0` before `DOWN`) and test every goal course (Goals A-E) rather than assuming the default highlighted preset or Goal A exercises all ending IDs.

---

## 19. Adreno 650 Vulkan & RecompOne Overlay Recovery

1. **Adreno 650 `USCALED` Fallback & TBDR Clears**:
   - Never gate GPU vertex submission on `VK_FORMAT_R8G8B8A8_USCALED` (`VK_FORMAT_FEATURE_VERTEX_BUFFER_BIT`), which is frequently unsupported on Adreno 650 Android 12/13 drivers and forces `D3DDECLTYPE_UBYTE4` skinned meshes onto CPU vertex shading. Bind `VK_FORMAT_R8G8B8A8_UNORM` and scale `round(V[i] * 255.0)` in the vertex shader via a specialization constant bit.
   - Prefer `VK_ATTACHMENT_LOAD_OP_CLEAR` when beginning a render pass on a fresh/switched target instead of `LOAD_OP_LOAD` + `vkCmdClearAttachments`, and use layout-specific `VkPipelineStageFlags`/`VkAccessFlags` barriers instead of `VK_PIPELINE_STAGE_ALL_COMMANDS_BIT`.
2. **RecompOne Overlay Funcmap Mismatch (`sotn.log`)**:
   - If `sotn.log` logs `[Dispatcher] Warning: unmapped call: 0x...` immediately after loading an overlay, verify `SoTN_Ultimate.json` points to the modded funcmap (e.g., `bo4.json`) rather than a vanilla one (`bobo4.json`).
   - Recompile only the affected overlay using a temporary single-overlay config with `RecompOne.Recompiler`, and add any unreachable `if (false)` cross-overlay references from other generated files (e.g., `selric2.cs`) to `patches/OverlayAliases.cs`.
   - If `sotn.log` instead logs `[Dispatcher] Skipping on-demand load of '<overlay>' at 0x... to prevent clobbering active overlay` (e.g., `no1` blocking `bo4`), the funcmap is already matched—the issue is the runtime dispatcher's active-overlay clobber guard preventing the stage transition from loading the target overlay.
   - **CD-ROM Sector LBA Registration Ordering (`LibCd.cs`)**: In `RecompOne.Runtime/sdk/LibCd.cs`, call `Dispatcher.LoadByLba(lba)` **before** `_cbReady` (`CdGetSector`) writes sectors to guest RAM and before `AdvancePos(1)` increments `CurrentLba`; otherwise `_pending` is `null` when `NotifyWrite` runs and overlays fall back to on-demand thrashing (`w0_000` / `w0_011`).
   - **Weapon/Consumable Overlay Shifts (`w0_XXX` / `w1_XXX`)**: If `generated/w0_*.cs` begins `DestroyEntity` with `Bios.Syscall` or `UNKOWN OP` (e.g., `w0_021` food items), `config_ultimate/funcmaps/w0_XXX.json` still has vanilla offsets. Scan `BIN/WEAPON0.BIN` for `0x27bdffe8` / `0x03e00008` (`jr $ra`), update `w0_XXX.json`, and regenerate both `w0_XXX.cs` and `w1_XXX.cs`.
   - **SOTN Ultimate v1.5 Split-Base `g_Status` & Saturn Menu Parity**: Only post-`equipBodyOrder` fields (`saveName`, `spellsLearnt`, stats, `wornEquipment`, `statsFamiliars`) shift `+0x14` (`Game.StatusAddr = 0x80097978u`); pre-`saveName` arrays (`relics[30]`, `spells[8]`, `equipHandCount[176]`, `equipBodyCount[93]`, `equipHandOrder[176]`, `equipBodyOrder[93]`) stay anchored at `Game.StatusBaseAddr = 0x80097964u`. `GodSpeedShoes` (relic 30) lives at `g_CastleFlags[0x2F0]` (`0x8003C0DCu`), `MOD_HOLDER_ITEM` / `MOD_STATUS_FLAGS` live at `saveName[10..11]` (`0x80097BAE..0x80097BAF`, bit `0x40` = PS1 balance), `DrawRelicsMenu` exposes all 31 relics (`0..30`, no skipped JP slots), and Saturn balance inserts `Holder` (`slot 7`) at visual row 2 (`ModEquipRow`, 8 rows total).
   - **Android Dual-Screen `Presentation` Snapshot & Map Reset Guard**: Capture `g_CastleMap` (`0x8006BB74`, `0x800` bytes, 2 bits/cell) and inventory on the game thread (`OnBeforePresentFrame`) into an immutable snapshot rather than polling RAM from an Android UI timer. Bypass the 5 Hz throttle immediately when leaving `GameState.Play` (`GameOver`, `MainMenu`, `Title`, `Ending`, `PrologueEnd`, or `DemoModeAddr` `0x80097914 != 0`), gate fresh-play reads on `Stages.Step == PlayStep.Default` (`0x80073060 == 3`) so `InitStatsAndGear` finishes clearing `g_CastleMap` (critical with `Skip Prologue`), invalidate on `PlayerLoadedEvent`/`SaveLoadedEvent`/`SaveStateManager.DoLoadState`, and set `WindowManagerFlags.NotFocusable` on the `Presentation` window so bottom-screen touches never steal gamepad focus. Under `net10.0-android` `<ImplicitUsings>`, alias `using GameState = Sotn.GameState;` (`Android.App.GameState` collision) and resolve `<AndroidAsset Include="assets\**\*" />` icons from `assets/tracker/{key}.png`.
   - **Stage Overlay Header Pointers & Interior `jr $ra` Splits (`stwrp.json` / `strwrp.json`)**: If `sotn.log` reports `Warning: unmapped call` inside a stage overlay (e.g., `wrp` `0x8018C654`, `0x8018C950`, `0x8018CA58`), audit `config_ultimate/funcmaps/<overlay>.json` against the `.BIN` for multi-function entries containing interior `jr $ra` (`0x03E00008`) instructions or swallowing overlay header code pointers (`base + 0x00..0x28`), split at real function boundaries, and regenerate `<overlay>.cs` (+ `OverlayAliases.cs` for any cross-overlay references).


---

## 20. Upstream Shared-Vulkan Rebase Checklist & Android Lifecycle Standards

1. **Android Sleep / Background Surface Lifecycle**:
   - Handle `SDL_APP_WILLENTERBACKGROUND` / `SDL_APP_DIDENTERBACKGROUND` and `SDL_APP_WILLENTERFOREGROUND` / `SDL_APP_DIDENTERFOREGROUND` in `SDL_PollEvent`. On background: silence haptics, drain any render-thread relay, call `vkDeviceWaitIdle`, and destroy `swapchain_`, `rendered_`, `swap_images_`, and `surface_` before Android tears down `ANativeWindow`.
   - Guard null `output_` in `VulkanDisplay::clear()`/`draw()`/`present()`, check `acquired_live_` before transitioning `swap_images_[swap_index_]` in `Context::present()`, and on Android do **not** set `swapchain_stale_ = true` on `VK_SUBOPTIMAL_KHR` (SurfaceFlinger returns it routinely for pre-transform hints and triggers per-frame `vkDeviceWaitIdle` + swapchain rebuilds); recreate only on `VK_ERROR_OUT_OF_DATE_KHR`, and defer empty `clear()` passes so they merge into the main scene's `VK_ATTACHMENT_LOAD_OP_CLEAR` pass.

2. **Adreno 650 TBDR, Relay & Handheld Defaults After Upstream Rebases**:
   - Verify `OR2_PS5_RELAY=1` (`d3d9_relay.cpp`) is enabled in `android/CMakeLists.txt`, `worker_count = 2` is enabled in `vk_context.cpp` for `OR2_ANDROID`, and `render_pass()` uses narrow `VkSubpassDependency` stage/access masks (`COLOR_ATTACHMENT_OUTPUT_BIT | EARLY_FRAGMENT_TESTS_BIT | LATE_FRAGMENT_TESTS_BIT`) rather than `VK_PIPELINE_STAGE_ALL_COMMANDS_BIT`.
   - Avoid editing `vk_context.hpp` unnecessarily during iteration: it is in `pc_vk_shaders.hpp`'s CMake `DEPENDS` and triggers a ~30-minute full `spirv-opt` rebuild.
   - Set Android handheld defaults (`DefaultAnisotropy = 4`, `DefaultReflectionSize = 256`, `DefaultReflectionRate = 2/6`, `DefaultGlowQuality = Medium`, `DefaultTrafficShadowDistance = 60`, `steering_curve_bypass = false`), map `OR2_ANDROID` in `button_family_default()` (Xbox), pass `"android"` to `set_video_backend()` so `DISPLAY MODE` is hidden, and preserve `PadLeft | PadRight` D-pad steering during `driving`.
   - In `frame_layout()`, size `!widescreen` frames to `output_aspect` when `output_aspect < 16/9` so 4:3 handhelds (Nova Pocket) are not windowboxed inside a 16:9 frame.
   - Pace `AndroidPresenter::draw()` at `16.5 ms` (`16500000 ns`) so `VK_PRESENT_MODE_FIFO_KHR` locks at 60.0 Hz without missing vsync due to OS sleep jitter.

---

## 21. Adreno 650 Vulkan 1.1, Zero-Copy `AHardwareBuffer` & AAudio Standards

1. **Vulkan 1.1 RenderPass Fallback & TBDR Cache**:
   - Gate `VK_KHR_dynamic_rendering` on `apiVersion >= VK_API_VERSION_1_3`; on Vulkan 1.1 devices (Adreno 650 Android 13 driver `512.746.0`), fall back to `VkRenderPass`/`VkFramebuffer` + `VK_EXT_extended_dynamic_state` + `vkCmdPipelineBarrier`, and set `STORE_OP_DONT_CARE` on offscreen depth/stencil attachments so tile memory is not flushed to DRAM.
   - Persist `VkPipelineCache` to `$HOME/vkr_pipe_cache.bin` across launches and prefer 32-bit `D24_UNORM_S8_UINT` over `D32_SFLOAT_S8_UINT` on Android.
2. **Zero-Copy `AHardwareBuffer` -> SDL GLES Presentation**:
   - Export rendered Vulkan frames via `R8G8B8A8_UNORM` `AHardwareBuffer` and bind in SDL GLES using `eglGetNativeClientBufferANDROID` + `eglCreateImageKHR` + `glEGLImageTargetTexture2DOES`. Cache `EGLImageKHR` handles keyed by `(ahb, w, h)` and clear the cache on resize.
   - Use `VKR_FRAMES=3` (triple-buffering) on `__ANDROID__` and link `android` (`target_link_libraries(vkr PUBLIC android)`); `VKR_FRAMES=2` serializes `vkWaitForFences` with SurfaceFlinger AHB presentation and causes ~45 FPS stalls at 1080p.
3. **Shader Precision vs. Depth Exactness**:
   - On Adreno 650, `precision mediump float;` and `-DNO_SAMPLE_MASK` in fragment shaders improve throughput, but **never** approximate per-pixel `W_DEPTH` on the vertex side—large terrain triangles suffer depth-clipping/z-fighting artifacts without exact per-pixel `W_DEPTH`.
4. **Android SDL / AAudio Buffer Tuning**:
   - For 60 FPS handheld ports using SDL audio over AAudio, use a `1024`-sample period with `max_queued = 24` and refill silence only when `queued == 0` to eliminate gargled/underrunning audio.

---

## 22. SDL2 Android Quit Lifecycle & Read-Only Storage Fallback

1. **Unblock `SDLActivity.onDestroy()` & Pause Audio**:
   - Handle `SDL_QUIT` and `SDL_APP_TERMINATING` inside the main event loop **and** inside any `g_android_paused` wait loop so `mSDLThread` exits cleanly instead of deadlocking `SDLActivity.onDestroy()`'s `mSDLThread.join()` on the Android UI thread.
   - Pause the SDL audio device (`SDL_PauseAudioDevice(..., 1)`) immediately on `SDL_APP_WILLENTERBACKGROUND` / `SDL_QUIT` and make `AudioOutput::submit()` a no-op returning `true` while paused so the audio queue never overflows (`PS5 audio queue stalled`) or plays in the background after quit.
2. **Read-Only Game Root Fallback (`options.ini` & `SaveGame`)**:
   - Probe writability of `retail_root` at startup; if read-only (e.g., MicroSD or SAF-only folders without All Files Access), store `options.ini` and `SaveGame` in `SDL_AndroidGetExternalStoragePath()` (`ext_dir`) and pass `has_root_packs ? retail_root : ext_dir` to `texture_packs_set_launch_folder(...)` so manual `retail_root/packs` still load while in-app downloaded packs under `ext_dir/packs` are immediately discoverable.

---

## 23. Android Gesture-Nav Menu, `DecorView` Init & ARM64 `xboxrecomp` Invariants

1. **Android 13+ Back / Gesture-Nav Menu Interception (`SilkActivity` / `SDLActivity`)**:
   - `OnKeyDown(Keycode.Back)` alone misses gesture navigation (`OnBackInvokedCallback`) and events consumed by `SDLSurface`. Intercept `Keycode.Back` / `Keycode.Menu` in `DispatchKeyEvent` (`KeyEventActions.Down && RepeatCount == 0`), override `OnBackPressed()`, and set `android:enableOnBackInvokedCallback="false"` in `AndroidManifest.xml`.
2. **`DecorView` Before `WindowInsetsController` (`DkrActivity`)**:
   - Call `getWindow().getDecorView()` *before* `hideSystemUi()` (`getWindow().getInsetsController()`) in `Activity.onCreate()`; otherwise `PhoneWindow.getInsetsController()` throws a `NullPointerException` on Android 11+.
3. **ARM64 `xboxrecomp` Memory Span & Unaligned Atomics**:
   - On `__ANDROID__`, reserve the full 4 GB guest span (`1 << 32`, `g_span_whole_window = 1`) in `xbox_memory_layout.c` so `0x80010000` (`g_kernel_memory`) and `XBOX_CONTIG_BASE` do not collide with existing `---p` guard mappings.
   - Never use 64-bit `__sync_fetch_and_or` (`ldsetal`) on `uint8_t voice_locked[]` in `apu_vp.c` on ARM64 (triggers `SIGBUS` `BUS_ADRALN`); use 1-byte `__atomic_store_n` / `__atomic_load_n` on non-MSVC targets.

---

## 24. Post-Rebase Android Performance-Invariant Verification

1. **Always Snapshot Before Rebasing**:
   - Before rebasing a downstream Android branch onto `upstream/main`, create a local backup branch (`git branch -f backup/<branch>-pre-rebase HEAD`).
2. **Mandatory Pre-Build Symbol Diff After Conflict Resolution**:
   - Whenever resolving merge/rebase conflicts in renderer, audio, or platform files (`vkr.c`, `vkr_backend.c`, `fb_present_sdl.c`, `vk_context.cpp`), diff `backup/<branch>-pre-rebase..HEAD` and verify **none** of the following mobile/Adreno 650 optimizations were silently dropped:
     - Frame buffering & presentation: `VKR_FRAMES 3`, `AHardwareBuffer` zero-copy (`has_ahb` / `xbox_FramebufferPublishAHB`), `16.5ms` FIFO pacing.
     - Shader & pipeline throughput: `vsh_spv` SPIR-V JIT, persistent `VkPipelineCache`, `D24_UNORM_S8_UINT` depth format, `-DNO_SAMPLE_MASK`.
     - TBDR & CPU overhead: `STORE_OP_DONT_CARE` on offscreen depth/stencil, `last_ub` uniform-buffer dedup, `last_st_words` stencil state dedup.
3. **Global Fault-Log Cap & Automated Invariant Gate (`xboxrecomp` / `SSX3`)**:
   - In `signals_log()` (`src/main.c`), cap total entries globally (`if (lines >= 2000) return;`) regardless of `si_code`—never gate only on `code == 2` (`SEGV_ACCERR`), or `SEGV_MAPERR` (`code == 1`) unbacked guest/MMIO faults will saturate storage with multi-GB `open`/`write`/`close` traffic and trip shader-compile watchdogs.
   - Pair `set_stencil()` `last_st_words` dedup and `vkr_draw`/`vkr_draw_vsh` `last_ub`/`ub_serial` updates with a deterministic `scripts/verify_android_invariants.py` check run before every post-rebase build.
4. **Fork README, `FUNDING.yml` & Directory Badge Standard**:
   - Include `.github/FUNDING.yml` (`github`, `ko_fi`, `buy_me_a_coffee`) and a single `Sponsor` badge (avoid per-platform sponsor badge clutter).
   - Standardize fork `README.md` headers with clickable Obtainium one-click import (`https://apps.obtainium.imranr.dev/redirect?r=obtainium://add/...`), `Verified: Retroid Pocket 5`, `License`, `Game Data: BYOD Required`, and verified live `DroidPorts`/`PlayPorted` directory badges (only add directory URLs after confirming they resolve and link to the fork).

---

## 25. Android Background-Thread JNI `HttpURLConnection` Pattern

When wiring a C++ background-thread HTTP/HTTPS callback (e.g., `pack_download_set_http`) on Android without adding native `libcurl`/TLS dependencies:
1. **Main-Thread Class & Method Caching**: Resolve `JavaVM*`, `NewGlobalRef(cls)` for the app Activity class, and `jmethodID` once on the **SDL main thread** during init. Calling `env->FindClass(...)` from a newly spawned `std::thread` uses the system classloader and fails to find app classes.
2. **RAII Thread Attach/Detach**: In the worker callback, check `g_jvm->GetEnv(...)`; if `JNI_EDETACHED`, call `AttachCurrentThread` and detach automatically on scope exit.
3. **Manual Redirect Loop & Accurate `Content-Length`**: Set `conn.setInstanceFollowRedirects(false)` and chase `301/302/303/307/308` manually (up to 10 hops, resolving relative `Location` via `new URL(url, loc)`) because Java's `HttpURLConnection` refuses automatic `HTTP <-> HTTPS` redirects. Set `Accept-Encoding: identity` so `getContentLengthLong()` reflects uncompressed bytes for progress indicators, and stream fixed 64 KiB chunks back via a `nativeHttpChunk(long ctx, byte[] data, int len, long total)` callback.

---

## 26. Android Touch-Overlay Layout Editor & Headless Visual QA

1. **Mask `Gravity` Axes Before Equality Checks**:
   - Android `Gravity.LEFT` (`0x03`) / `Gravity.START` (`0x00800003`) have `Gravity.CENTER_HORIZONTAL` (`0x01`) set, and `Gravity.TOP` (`0x30`) has `Gravity.CENTER_VERTICAL` (`0x10`) set. Always mask with `Gravity.RELATIVE_HORIZONTAL_GRAVITY_MASK` and `Gravity.VERTICAL_GRAVITY_MASK` before comparing `==`, or default-anchored controls collapse to screen center.
2. **Explicit `WRAP_CONTENT` on Rows Inside `WRAP_CONTENT` Toolbars**:
   - Calling `verticalBar.addView(row)` without explicit `LayoutParams(WRAP_CONTENT, WRAP_CONTENT)` defaults `row` to `MATCH_PARENT` width, causing the parent card to size to a narrower sibling row and clip trailing toolbar buttons.
3. **Cutout-Safe Persistence & Zero-Allocation Hot Path**:
   - Persist customized control positions as normalized `(0.0..1.0)` centers within `DisplayCutout` safe insets plus per-control scale and global opacity in `SharedPreferences`, re-applying on `OnLayoutChangeListener` / `OnApplyWindowInsetsListener`.
   - Use `View.setForeground()` (API 23+) for Edit Mode borders and a single `if (mEditMode)` branch in `OnTouchListener` (zero extra views or allocations in gameplay). Anchor drags from `view.getLeft()/getTop()` + `rawX/rawY` deltas with an `ACTION_POINTER_UP` anchor-reset flag to prevent sub-pixel stall and post-pinch jumps.
4. **Headless Visual QA on Gamepad Handhelds**:
   - Because handhelds with built-in gamepads (RP5) auto-hide touch overlays, wire non-persistent debug intent extras (`force_touch_overlay`, `open_touch_editor`, `reset_touch_layout`) in both `onCreate` and `onNewIntent` (for `singleTask`), queue editor entry FIFO on the overlay `Handler`, and visually inspect `screencap` frames across default, edit, moved/scaled, cold-restart, reset, and gamepad auto-hide states.

---

## 27. ARM Mali Vulkan PSO Safety & Shader-Gen Header Build Guard

1. **ARM Mali (`vendorID == 0x13B5`) Pipeline Compilation & Startup Breadcrumbs**:
   - Multi-threaded `vkCreateGraphicsPipelines` into a shared `VkPipelineCache` and large pre-swapchain cold PSO warmups (e.g., thousands of baked states or Frame-1 blocking `catalogue_warm(-1.0)`) deadlock/black-screen on ARM Mali-G57/Mali-G77 drivers.
   - Detect `properties_.vendorID == 0x13B5u` on Android to force single-threaded on-demand pipeline compilation, serialize background `vkGetPipelineCacheData` cache saves against pipeline creation, skip bundled cold pre-warms (while preserving `vulkan-pipelines.cache` load/save), and default to serial primary command-buffer recording (`worker_count = 0`).
   - Emit one-shot Android Vulkan startup breadcrumbs (`[vk-init]` GPU/vendor/driver/API/mali flag, warmup complete, first swapchain acquire, first swapchain present) so user logs isolate any future driver stall immediately.

2. **Avoid Shader-Gen Header `DEPENDS` (`outrun2-decomp`)**:
   - Before editing Vulkan headers in `outrun2-decomp`, check `android/CMakeLists.txt` `compile_vulkan_shaders.py` `DEPENDS`. Modifying `src/render/vulkan/vk_context.hpp` triggers a ~30-minute full SPIR-V shader regeneration; keep Android-only Vulkan guards, mutexes, and startup breadcrumbs in `.cpp` files (`vk_context.cpp`, `vk_d3d9.cpp`) using file-static helpers to preserve ~20s incremental NDK builds.

3. **ARM Mali / Non-Adreno MSAA, Sampler, CompositeAlpha & Vulkan 1.0 Loader Fallbacks (`outrun2-decomp` `#8`)**:
   - ARM Mali-G57/Mali-G77 (`0x13B5`) and other non-Adreno GPUs (`PowerVR 0x1010`, `Xclipse 0x144D`) commonly omit `VK_SAMPLE_COUNT_2_BIT` (`2x MSAA`, exposing only `1x`/`4x`). On Android ports whose shared video backend defaults `msaa2_=true`, always intersect `framebufferColorSampleCounts & framebufferDepthSampleCounts & framebufferStencilSampleCounts` and call `set_msaa_available(...)` + `set_transparency_sample_available(...)` before `attach()` (logging supported sample bits in `[vk-init]`/`[vk-video]`).
   - Clamp unsupported persisted `options.ini` sample counts to `VK_SAMPLE_COUNT_1_BIT` (log once) in `begin_frame()` instead of throwing, never assume `VK_SAMPLER_ADDRESS_MODE_MIRROR_CLAMP_TO_EDGE`, `VK_EXT_custom_border_color`, or `VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR` exist without querying device capabilities/extensions first, and load `vkGetPhysicalDeviceFeatures2` optionally so Vulkan 1.0 mobile drivers don't abort at loader init.
