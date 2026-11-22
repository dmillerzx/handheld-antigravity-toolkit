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
