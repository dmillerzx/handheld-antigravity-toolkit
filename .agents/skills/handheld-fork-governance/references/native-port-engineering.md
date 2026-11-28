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
