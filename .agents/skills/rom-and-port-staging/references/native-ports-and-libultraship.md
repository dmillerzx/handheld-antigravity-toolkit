# Native Android Ports, LibUltraShip & SAF/AMOLED Standards

## 3. Native Android Port Configurations (e.g., Perfect Dark)

For standalone native Android ports (such as `com.perfectdark.port`), configure modern twin-stick FPS controls matching Xbox Live Arcade (*Duty Calls* / *Spartan*) presets:

### Perfect Dark Engine Invariants (`libpd.so`)
1. **`StickCButtons = 0`**: Prevents quantization of the right analog stick into 4-way discrete digital pulses. Delivers raw 360° analog pitch/yaw to `rstick_x` and `rstick_y`.
2. **Control Style 8 ("Ext")**: In `bmoveProcessInput`, true analog look code is gated behind `cmp w20, #8`. In-game control style MUST be set to **"Ext"** (never 1.1 or 1.2 Solitaire).
3. **`MouseAimMode = 1`**: Locks reticle dead-center on screen, eliminating the sluggish N64 floating cursor bounding box.
4. **`CrosshairSway = 0`**: Disables weapon wobble during locomotion.
5. **In-Game `Lookspring = OFF`**: Prevents the camera from auto-leveling the vertical pitch to horizon when moving forward.
6. **Key Action Binds**:
   - `Z_TRIG = JOY1_RTRIGGER` (RT Fire)
   - `R_TRIG = JOY1_LTRIGGER` (LT Precision Aim/Zoom)
   - `L_TRIG = JOY1_LSHOULDER, JOY1_RSHOULDER` (RB/LB Alt-Fire / Weapon Function)
   - `X_BUTTON = JOY1_X` with `UseKeyReloads = 1` (Dedicated Reload)
   - `Y_BUTTON = JOY1_Y` (Next Weapon)
   - `A_BUTTON = JOY1_A` (Action / Open Doors / Accept)
   - `B_BUTTON = JOY1_B` / `CANCEL_BUTTON = JOY1_B, JOY1_BACK` (Cancel / Back)
   - `CK_8000 = JOY1_B, JOY1_RSTICK` (Cycle Crouch on B and R3 Click)
- Profile maintained in `configs/ports/perfect_dark/pd.ini` and staged via `stage_port_configs()`.

### B. Super Mario 64 ALO (`com.izzyagamer.sm64alo`)
- Built natively on Snapdragon 865 with 60 FPS animation interpolation and 1080p widescreen canvas.
- Deployed touchless binary (`sm64.alo.clean.apk`) removing hardcoded touch overlays.
- Controller profile:
  - `key_z` bound to ZL (`101a`) + L1 (`1009`) + L3 (`1007`) for responsive crouch/ground-pound/long-jump.
  - `key_b` bound to both X (`1002`) and B (`1001`) for versatile attack/dive.
  - `key_r` bound to R1 (`100a`) and ZR (`101b`).
  - BetterCamera 360° analog stick look active (`bettercam_analog true`, sensitivity 70).
  - VSync enabled (`vsync true`) locking 60.0 FPS without tearing.

### C. Sonic Mania Plus (`com.decomp.rsdkv5`)
- Decompilation engine installed via `com.decomp.rsdkv5`.
- Data file `Data.rsdk` (208 MB) and `Settings.ini` staged to `/sdcard/RSDK/v5/` and `/sdcard/Android/data/com.decomp.rsdkv5/files/`.
- 1080p 60 FPS native rendering with physical controller auto-detection.

### D. GoldenEye 007 Recomp (`com.sunjaycy.goldeneye`)
- Requires game files and `default.xex` located directly in the root files folder `/sdcard/Android/data/com.sunjaycy.goldeneye/files/` (never nested under `files/assets/`, which causes missing asset errors).
- **30 FPS Lock Invariant (`user/ge_cvars.txt`)**: In `librexruntimerd.so`, `max_fps` only applies when `vsync=false` (*"Frame rate cap in Hz when vsync is off"*). Setting `max_fps=30` alone leaves `vsync=true` and runs unlocked at 40–67 FPS with heavy frame-time spikes. Always pair `max_fps=30` with `vsync=false`:
  ```ini
  max_fps=30
  vsync=false
  window_width=1280
  window_height=720
  postfx_enabled=false
  native_2x_msaa=false
  anisotropic_override=1
  async_shader_compilation=true
  ```
- **GPU Sync Deadlock Guardrail**: Never set `vulkan_readback_resolve=false`, `readback_memexport=false`, `vulkan_readback_memexport=false`, or `occlusion_query_enable=false` in `ge_cvars.txt`—doing so causes `GEWATCHDOG TOTAL-FREEZE` during boot.
- **In-Game Settings & Diagnostics**: `4. HELP & OPTIONS -> Other Settings` only exposes audio, HUD/aim, and aspect-ratio toggles (no FPS/graphics-quality controls). Use `ge_fps_overlay=true` and `ge_spike_log=true` to inspect `GEFPS`, `GESHOWN`, and `GESPIKE` stage breakdowns in `ge.log`. Press **RB** in-game for Classic N64 60 FPS visuals.

### E. CannonBall Arcade OutRun (`CannonBall - OutRun.game`)
- Deploys Libretro CannonBall core (`cannonball_libretro_android.so`) to `/storage/<SD_ID>/RetroArch/cores/`.
- Arcade Revision B ROMs and engine data staged to `/storage/<SD_ID>/RetroArch/system/cannonball/`.
- Configured with 60 FPS, 16:9 widescreen, and high-res rendering via `Cannonball.opt`.
- Eliminates 32-bit PC container overhead for OutRun on RP5.

### F. Golden Sun Recompiled (`io.github.shmargus.gsrecomp`)
- Bring-your-own-ROM on-device C++ compiler for *Golden Sun: The Broken Seal* and *The Lost Age* (pre-release GitHub channel; set `"includePrereleases": true` in Obtainium).
- Staged ROMs reside in `/sdcard/Golden Sun Recompiled/ROMs/`.
- **RP5 Optimal Settings**: `View size: Extra Wide` (`480x320` envelope) + `Aspect ratio: 16:9` (`480x270` -> exact **4x integer scale** on 1920×1080), `Sharp pixels: ON`, `V-Sync: ON`, and uncheck both `Show on-screen buttons` and `Show speed-up button` (`>>`) in **Controls**.

### G. SSX 3 (`com.douglashalse.ssx3`)
- **PAL Disc Invariant**: Compiled against the **PAL** Original Xbox disc image (`.iso`/`.xiso`); refuses USA (`45410004`, XBE `1847296` bytes) and Japanese discs.
- **GPU Requirement**: Requires Vulkan 1.3 + `VK_KHR_push_descriptor` (supported by RP5 Adreno 650).

---

## 4. LibUltraShip & Torch Decompilation Ports Runbook

Applies to HarbourMasters LibUltraShip ports: **Ship of Harkinian** (`com.dishii.soh`), **2 Ship 2 Harkinian** (`com.dishii.mm`), **Star Fox 64 Starship** (`com.starship.android`), and **Paper Mario 64 PaperBoat** (`dev.net64.paperboat`).

### A. Upstream CI Discovery
- HarbourMasters repositories compile automated Android artifacts (`*.apk`) on push to `develop`.
- Download artifacts via GitHub CLI:
  ```powershell
  gh run download <run_id> --repo <owner/repo> --dir scratch/<port>_run
  ```
- Staged APKs reside in `apks/ports/<name>.apk`.

### B. Zero-Touch On-Device Torch Extraction
Rather than running complex host-side desktop extraction tools, LibUltraShip Android APKs embed the C++ `Torch` asset extractor inside `libmain.so`:
1. Push verified clean N64 ROM to the app's external files directory as `baserom.us.z64`:
   ```powershell
   adb -s <serial> shell "mkdir -p /sdcard/Android/data/<package>/files/"
   adb -s <serial> push "<clean_rom.z64>" "/sdcard/Android/data/<package>/files/baserom.us.z64"
   ```
2. Grant storage permissions:
   ```powershell
   adb -s <serial> shell "appops set <package> MANAGE_EXTERNAL_STORAGE allow"
   ```
3. Launch `LauncherActivity`:
   ```powershell
   adb -s <serial> shell "am start -n <package>/.LauncherActivity"
   ```
4. The launcher executes `Torch` in a background worker, unpacks `config.yml`, hashes the ROM, and generates `*.o2r` (e.g. `pm64.o2r` 40.1 MB) and `torch.hash.yml`. The launcher exits via `Runtime.exit()` once finished, cleanly releasing memory.

### C. Headless Config Tuning & Touch Control Suppression
In `/sdcard/Android/data/<package>/files/<port>.cfg.json`:
- Suppress on-screen virtual buttons:
  ```json
  "gTouchControls": {
      "EditMode": 0,
      "Enabled": 0,
      "Opacity": 0.8,
      "Scale": 1.0
  }
  ```
- Align backend ID to OpenGL:
  ```json
  "Window": {
      "AudioBackend": "sdl",
      "Backend": {
          "Id": 1,
          "Name": "OpenGL"
      }
  }
  ```

### D. ES-DE Launcher Registration
Register the port in the canonical MicroSD launcher path:
```powershell
adb -s <serial> shell "echo '<package>' > '/storage/<SD_ID>/ROMs/ports/<Title>.app'"
```
Dispatched cleanly by ES-DE via `<command label="Android App">%ANDROIDAPP%=%FILEINJECT%</command>` in `es_systems.xml`.

### E. OpenGLES Fast3D Shader Limitations & Mupen64Plus FZ Fallback
- In LibUltraShip ports under Android OpenGLES (e.g., PaperBoat `dev.net64.paperboat`), 2D paletted textures (CI4, CI8, IA fonts, UI text cards, and character billboard sprites) experience severe vertical striping/aliasing due to Fast3D GLES palette sampling math (`paletteSample()` in `palette.glsli` / `interpreter.cpp`). 3D polygon geometry renders normally at 60 FPS.
- This is an upstream shader/engine defect and cannot be resolved by editing `paperboat.cfg.json` CVars on-device. Tracked upstream in [HarbourMasters/PaperBoat#274](https://github.com/HarbourMasters/PaperBoat/issues/274).
- For immediate 1080p 60 FPS playthroughs with high-resolution texture packs, maintain clean Deflate 9 `.n64.zip` archives in `/storage/<SD_ID>/ROMs/n64/` playable via standalone **Mupen64Plus FZ**.

---

## 5. Native Android Port APK Asset & Launcher Icon Injection Runbook

Community native ports frequently lack `res/mipmap` drawables and `android:icon` manifest attributes, causing Android 13 to fall back to a placeholder icon (purple circle with white Android robot).

### A. APK Decompilation
Disassemble the port APK without altering dex bytecode:
```powershell
java -jar scratch/tools/apktool.jar d "apks/ports/<port>.apk" -o "scratch/<port>_src" -f
```

### B. Master Badge Geometry & Mipmap Generation
1. **Official Artwork Invariant (Never Use AI-Generated Art)**: Always source authentic official game logos/box art rather than AI-generated custom emblems:
   - Fetch official `Named_Boxarts/` or `Named_Titles/` PNGs from `libretro-thumbnails` on GitHub via `gh api` + `curl.exe` (e.g. `Nintendo_-_Game_Boy_Advance`, `Nintendo_-_Nintendo_64`, `Microsoft_-_Xbox`).
   - Crop out console spines, banners, and ESRB/rating badges to isolate the official game logo and key artwork.
   - Sample a matching edge color for `ic_launcher_background` and scale the cropped artwork to ~72–84% inside the 1024×1024 adaptive foreground so nothing clips under circle/squircle masks.
2. Generate the complete density suite using PIL:
   - `mipmap-mdpi`: 48x48 (standard), 108x108 (adaptive)
   - `mipmap-hdpi`: 72x72 (standard), 162x162 (adaptive)
   - `mipmap-xhdpi`: 96x96 (standard), 216x216 (adaptive)
   - `mipmap-xxhdpi`: 144x144 (standard), 324x324 (adaptive)
   - `mipmap-xxxhdpi`: 192x192 (standard), 432x432 (adaptive)
3. Stage `ic_launcher.png`, `ic_launcher_round.png`, and `ic_launcher_foreground.png`.
4. Configure adaptive vector definition in `res/mipmap-anydpi-v26/ic_launcher.xml` and `ic_launcher_round.xml` referencing `@color/ic_launcher_background` (`#FF101216`).

### C. Manifest Injection
In `AndroidManifest.xml`, update `<application>` and launcher `<activity>`:
```xml
<application android:icon="@mipmap/ic_launcher"
             android:roundIcon="@mipmap/ic_launcher_round"
             android:isGame="true" ...>
    <activity android:icon="@mipmap/ic_launcher"
              android:roundIcon="@mipmap/ic_launcher_round" ...>
```

### D. Recompilation & Alignment Signing
```powershell
java -jar scratch/tools/apktool.jar b "scratch/<port>_src" -o "scratch/<port>_unaligned.apk"
java -jar scratch/tools/uber-apk-signer.jar -a "scratch/<port>_unaligned.apk" -o "apks/ports/" --allowResign
```

### E. Data Protection Invariant During Signature Migration
When replacing an existing installation whose signing key differs:
1. `adb install -r` rejects with `INSTALL_FAILED_UPDATE_INCOMPATIBLE`.
2. **SAFETY INVARIANT**: Never run `pm uninstall` without first backing up game assets and saves:
   ```powershell
   adb shell "mkdir -p /sdcard/<port>_backup && cp -r /sdcard/Android/data/<package>/files/* /sdcard/<port>_backup/"
   ```
3. Execute `adb shell pm uninstall <package>`.
4. Install rebuilt APK: `adb install "apks/ports/<rebuilt>.apk"`.
5. Restore files:
   ```powershell
   adb shell "mkdir -p /sdcard/Android/data/<package>/files && cp -r /sdcard/<port>_backup/* /sdcard/Android/data/<package>/files/"
   ```
6. Grant storage access: `adb shell appops set <package> MANAGE_EXTERNAL_STORAGE allow`.

### F. Frontend Media Mirroring
Mirror master icon PNG to ES-DE frontend media paths:
- `/sdcard/ES-DE/downloaded_media/ports/covers/<Title>.png`
- `/storage/<SD_ID>/ROMs/ports/media/covers/<Title>.png`

---

## 17. Static Recompilation Native Port Ingestion & AMOLED Configuration Runbook (Laws 24 & 25)

When deploying and configuring static recompilation ports and native Android decompilations on dedicated handheld hardware (Retroid Pocket 5):

### A. Android Storage Access Framework (SAF) DocumentsUI Staging (Law 24)
Deep directory traversal and continuous scrolling inside `com.android.documentsui` file pickers can produce swipe gesture release (`ACTION_UP`) events in the upper screen zone, triggering clicks on `BROWSE FILES IN OTHER APPS` and launching foreign background applications.

**Deterministic 1-Tap Staging Protocol**:
1. Copy the target ROM temporarily to internal storage:
   ```powershell
   adb -s <serial> push "<local_rom_path>" /sdcard/Download/<filename>
   ```
2. Launch the port's file picker activity.
3. Open the navigation drawer (`Show roots` hamburger icon) at coordinates `(x=63, y=108)`:
   ```powershell
   adb -s <serial> shell input tap 63 108
   ```
4. Select `Downloads` (pinned at `(x=300, y=860)`):
   ```powershell
   adb -s <serial> shell input tap 300 860
   ```
5. Tap the target ROM card directly at the root grid (e.g. `(x=300, y=360)`).
6. Clean up the temporary staged file immediately after ingestion:
   ```powershell
   adb -s <serial> shell rm /sdcard/Download/<filename>
   ```

### B. Native Handheld Port AMOLED Pillarbox & Touch Suppression Standard (Law 25)

#### 1. The Legend of Zelda: The Minish Cap (Project Picori)
- **Package**: `org.projectpicori.picori`
- **Config Path**: `/sdcard/Android/data/org.projectpicori.picori/files/config.json`
- **AMOLED Pillarbox Invariant**:
  - ❌ `"bg_fill": "blurred"` performs bilinear stretching rather than Gaussian blur, creating duplicate vertical slice artifacts in the 150px side pillarboxes on 1080p OLED displays.
  - ✅ `"bg_fill": "black"` powers off OLED pixels in the pillarbox bars, saving battery and eliminating visual artifacts.
- **Widescreen & Display Calibration**:
  ```json
  {
    "scale": "16:9",
    "bg_fill": "black",
    "menu_hint_seen": true
  }
  ```

#### 2. Donkey Kong 64 Recompiled
- **Package**: `dev.dk64recomp.dk64recomp`
- **Activity**: `dev.dk64recomp.dk64recomp/.MainActivity`
- **Touch Overlay Suppression**:
  - The Android port includes an on-screen touch controller overlay that obscures gameplay on handheld hardware.
  - Suppress touch controls by tapping the virtual pad toggle button centroid at `(x=1820, y=930)` (`VirtualPadView.toggleHit`).

#### 3. Final Fantasy Tactics Advance Recompiled
- **Package**: `dev.recompiled.ffta`
- **ROM Ingestion**:
  - Stage the GBA ROM directly to `/sdcard/Android/data/dev.recompiled.ffta/files/roms/ffta_usa.gba` to bypass the file picker completely.
- **Touch Overlay Suppression**:
  - Suppress on-screen virtual pads by injecting preferences into `shared_prefs/video_audio_input.xml`:
    ```xml
    <?xml version='1.0' encoding='utf-8' standalone='yes' ?>
    <map>
        <boolean name="controls" value="false" />
        <float name="opacity" value="0.0" />
    </map>
    ```

### C. Binary-Safe PowerShell Screenshot Protocol
PowerShell redirects stdout text streams with UTF-16LE encoding and BOM headers, corrupting PNG files when using `adb exec-out screencap -p > screen.png`.
Always use device-side capture and pull:
```powershell
adb -s <serial> shell screencap -p /sdcard/screen.png
adb -s <serial> pull /sdcard/screen.png .\screen.png
adb -s <serial> shell rm /sdcard/screen.png
```

---

## 19. GoldenEye 007 XBLA (Android) & SOTN Ultimate (RecompOne) Port Standards

### A. GoldenEye 007 XBLA (`com.sunjaycy.goldeneye`) Pathing & Adreno 650 Tuning
1. **Asset Resolution & `GameSetupActivity` Loop Prevention**:
   - The runtime checks `/sdcard/Android/data/com.sunjaycy.goldeneye/files/user/ge_game_path.txt` for the root retail XBLA dump (e.g. `/storage/emulated/0/goldeneye`), which must contain `default.xex`, audio banks (`music.xwb`, `sfx.xwb`), and the `files/` asset tree (`loc`, `misc`, `new`, `original`, `texture`).
   - If `files/` is missing in internal sandbox storage and `ge_game_path.txt` is unset, the binary writes `GEMISSING` to `user/ge_missing_files.txt` and aborts into `GameSetupActivity` prompting to re-select the game folder. Fix by writing the valid path to `user/ge_game_path.txt` and deleting `user/ge_missing_files.txt`.
2. **Adreno 650 (RP5) Vulkan & `ge_cvars.txt` Governance**:
   - Remastered HD mode submits ~1,436–1,688 draw calls/frame (~34.8 ms GPU time + write-watch page faults `wrm=16.0ms`), exceeding the 16.67 ms 60 FPS budget. **Pressing RB (Right Bumper)** toggles instantly between Remastered HD (~30 FPS) and Classic 1997 graphics (60 FPS).
   - For playable Remastered HD on RP5, cap at 30 FPS and disable heavy EDRAM/post-FX features in `user/ge_cvars.txt` (mirrored in `configs/goldeneye_cvars.txt`):
     ```text
     max_fps=30
     window_width=1280
     window_height=720
     postfx_enabled=false
     native_2x_msaa=false
     anisotropic_override=1
     async_shader_compilation=true
     ```
   - **Never** enable `render_target_path_vulkan=fbo`, `fifo_relaxed`, or `direct_host_resolve` on Adreno 650—they double `VulkanPresenter` paint time (~69.5 ms) and cause 50% frame drops.

### B. Castlevania: SOTN Ultimate (`src_symphony_recomp` / RecompOne Android)
1. **Ultimate v1.5 Disc Requirement, Funcmaps & `RandoPatch` Pruning**:
   - `SymphonyRecomp-Ultimate-Android` (`v0.14+`) targets **SOTN Ultimate v1.5** and requires a user-supplied, pre-patched **SOTN Ultimate v1.5** `.bin`/`.cue` disc image.
   - Recompiling PS1 overlays (`DRA.BIN` + 45 stage overlays) must use the hack's de-overlapped `config_ultimate/funcmap/*.json` tables and `config_ultimate/SoTN_Ultimate.json`, with Vanilla `SEL.BIN` signature checks updated (`0x801A78B4` -> `0x801B0214` for `"Inpu"`) and incompatible Vanilla `RandoPatch.`/`Randomizer.` `mode=REPLACE` hooks pruned.
   - **Always delete `scratch/<stage>_out/`** after copying `<stage>.cs` into `generated/`—`RecompOne.SoTN.csproj`'s `**/*.cs` glob otherwise compiles duplicate `Entry` and `SoTN_<stage>` types (`CS0101`/`CS0111`).
2. **`.NET` Android Universal Publish Output Path**:
   - Build via `dotnet restore` -> `dotnet clean -c Release` -> `dotnet publish RecompOne.SoTN.Android.csproj -c Release -p:AndroidPackageFormat=apk` (do **not** pass `-r android-arm64`, which strips `n_1onCreate` from `libxamarin-app.so` on multi-RID configs).
   - Output APK path: `bin/Release/net10.0-android/publish/com.blacklabelhq.sotn-Signed.apk`.
3. **Native Widescreen & Intro Protection**:
   - Native widescreen (`WidescreenPatch.cs` / `RoomFill.cs`) expands the internal viewport horizontally (switchable via `R3` / `SELECT+START` / `Guide` → Display → Aspect ratio). Default `WidescreenOptions.OriginalAspect` to `false` under `#if ANDROID` and set `"widescreen.original_aspect": false, "widescreen.aspect": 1.7777778` in `settings.json`.
   - Narrow-room and shifted-table edge cases in Prologue (`rno0`) and Castle Entrance (`NO3.BIN`) require `VanillaGuard` bounds checks.



