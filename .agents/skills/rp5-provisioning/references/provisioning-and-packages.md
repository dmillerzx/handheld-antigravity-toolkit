# RP5 Provisioning Checklist, Emulator Specs & Package Reference

## 1. Provisioning Checklist (`scripts/setup_rp5.py` / `scripts/provision_all.ps1`)

| Stage | Action | Verification Command |
|---|---|---|
| **Connectivity** | Confirm device is online and authorized | `adb devices` |
| **Phantom Process** | Disable Android 13 phantom process restrictions (`max_phantom_processes 2147483647`, `settings_enable_monitor_phantom_procs false`) | `adb shell "/system/bin/device_config get activity_manager max_phantom_processes"` |
| **Storage Scaffolding** | Create canonical directories | `adb shell "ls -la /sdcard/bios /storage/<SD_ID>"` |
| **Obtainium Staging** | Push `rp5_master_obtainium.json` to `/sdcard/Download/` (2-level `intermediateLink` for RetroArch) | `adb shell "ls -l /sdcard/Download/rp5_master_obtainium.json"` |
| **ES-DE Pre-Config** | Push `es_settings.xml` & validate `es_systems.xml` schema (`%DATA%=%ROMSAF%`) | `adb shell "cat /sdcard/ES-DE/custom_systems/es_systems.xml"` |
| **Turnip Drivers** | Stage Mesa Turnip GPU drivers (`turnip_v24.3.0_R9v2.zip` baseline) in `/sdcard/Download/drivers/` | `adb shell "ls -la /sdcard/Download/drivers"` |
| **Hardware Tuning** | Lockscreen off, overlay hidden (`is_show_floatingIcon 0`), auto-rotate off (`accelerometer_rotation 0`), fan smart (`fan_mode 4`), Xbox style (`persist.sys.gamepad.type 0`), Both triggers (`persist.sys.trigger.mode 2`), Performance mode (`performance_mode 1`, Never High), OLED display saturation (`0.90` default, `0.70` sRGB; auto adaptation disabled) | `adb shell "getprop persist.sys.trigger.mode; settings get system fan_mode; settings get system performance_mode; getprop persist.sys.sf.color_saturation"` |
| **DroidDeck & Steam** | Stage DroidDeck 720p/FSR profile (`DXVK_ASYNC=1`, `MESA_VK_WSI_PRESENT_MODE=mailbox`, `TU_DEBUG=noconform`), `libraryfolders.vdf` (drive `D:\\`), and Sony Vita firmware (`PSP2UPDAT.PUP`) | `adb shell "cat /sdcard/DroidDeck/config.json"` |
| **RetroArch 2D Engine** | Deploy Vulkan, Ozone, frame delay 4, run-ahead 1 frame, 48ms OpenSLES, Genesis Model 1 LPF (range 60, YM2612 MAME), SNES Gaussian (Snes9x), Gambatte Sinc, GBA 5.5kHz IIR DSP (`gba_lowpass.dsp`) + `mGBA.slangp` | `adb shell "ls -la /storage/<SD_ID>/RetroArch/filters/audio"` |
| **2D/Arcade Cores** | Fetch frontend assets; executable `.so` cores must be downloaded via in-app Online Updater (Android 13 `classloader-namespace` prevents `dlopen` from external storage) | `adb shell "ls -la /storage/<SD_ID>/RetroArch/cores"` |
| **Standalone 3D Profiles** | Inject tuned Vulkan/audio profiles (details below) | `adb shell "cat /sdcard/Android/data/org.dolphinemu.dolphinemu/files/Config/Dolphin.ini"` |
| **Universal Patches** | Stage 4,700+ PS2 `.pnach` cheats & 550 GameCube per-game profiles in `patches/gcn/` | `adb shell "ls /sdcard/Android/data/org.dolphinemu.dolphinemu/files/GameSettings"` |
| **Save Backup Sync** | Mirror saves, states, and memory cards to `/storage/<SD_ID>/Saves_Backup/latest/` | `adb shell "ls -la /storage/<SD_ID>/Saves_Backup/latest"` |
| **Permissions** | Grant `MANAGE_EXTERNAL_STORAGE` across emulators/frontends & `REQUEST_INSTALL_PACKAGES` for Obtainium/DroidDeck | `adb shell "appops get <package> MANAGE_EXTERNAL_STORAGE"` |
| **Native Port Profiles** | Stage Perfect Dark XBLA Duty Calls profile, SM64 ALO touchless/BetterCamera/ZL multi-bind, Sonic Mania RSDKv5, GoldenEye root files + gunbarrel icon, CannonBall OutRun | `adb shell "cat /sdcard/Android/data/com.perfectdark.port/files/pd.ini"` |
| **LibUltraShip Ports** | Verify `baserom.us.z64` extraction generates `*.o2r`, touch overlay disabled (`"Enabled": 0`), backend ID 1 OpenGL, ES-DE `.app` registered | `adb shell "ls -l /sdcard/Android/data/dev.net64.paperboat/files/pm64.o2r"` |
| **Xbox (hakuX) ROMs** | Staged to `/storage/<SD_ID>/ROMs/xbox/` formatted as trimmed XDVDFS `.iso` via `extract-xiso -c` | `adb shell "ls -la /storage/<SD_ID>/ROMs/xbox"` |

---

## 2. Standalone 3D Emulator Profiles

- **ARM SX2 (PS2 Primary)**: Direct boot via `%EMULATOR_ARMSX2% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%`. 2.0x 1080p Vulkan, `AspectRatio = 16:9`, `Crop = 1`, `CropMode = Overscan`, `HardwareDownloadMode = 1` (Disable Readbacks), `touchControllerOpacity = 0`.
- **NetherSX2 (PS2 Fallback)**: 2.25x 1080p SPU2 Catmull-Rom interpolation, `AspectRatio = 16:9`, `Crop = 1`, `CropMode = Overscan`.
- **DuckStation (PS1)**: 5x 1080p PGXP, Cubeb 20ms low latency audio.
- **Dolphin (GameCube & Wii)**: 2.5x 1080p OpenSLES DSP audio, analog triggers (`L=Axis 22+`, `R=Axis 23+`). Global `SIDevice0 = 6`, `WiimoteSource0 = 1`, `WiimoteEnableGCControllers = True`. Global `GFX.ini` leaves `AspectRatio = 0` (Auto), while `[Wii] Widescreen = True` auto-scales 16:9 Wii games. Guard: skip `GCPadNew.ini` / `WiimoteNew.ini` if already present.
- **PPSSPP (PSP)**: 4x 1080p 16x Anisotropic filtering.
- **Flycast (Dreamcast)**: 2x 1080p Widescreen.
- **Azahar (3DS)**: 3x 1080p Mesa Turnip driver, async shader compilation.
- **Vita3K (PS Vita)**: 2x 1080p Vulkan, `initial-setup: false`, `backend-renderer: Vulkan`, `pref-path: "/storage/emulated/0/Android/data/org.vita3k.emulator/files/vita"`, overlay opacity 0.

### Architecture-Driven Platform Routing Heuristic
- **Bespoke Console Titles**: Native PS2 titles (*Gran Turismo 4*, *God of War*) run locked 60 FPS at 2.0x 1080p on SD865.
- **PC/Xbox-Ported Outliers**: DirectX 8/9 ported titles (*OutRun 2006*) fight PS2 hardware. Route to PSP (PPSSPP 4x 1080p 444 MHz locked 60 FPS), GameCube (Dolphin 2.5x 1080p), or Native PC (DroidDeck / Wine).

---

## 3. Emulator Package Reference & Distribution Channels

### Google Play Store (Manual install / no standalone GitHub APKs)
- **Dolphin (GameCube / Wii)**: `org.dolphinemu.dolphinemu`
- **DuckStation (PS1)**: `com.github.stenzek.duckstation`

### Tracked via Obtainium (`rp5_master_obtainium.json`) & Staged APKs
- **Obtainium App Updater**: `dev.imranr.obtainium`
- **ES-DE Frontend**: `org.es_de.frontend`
- **RetroArch (64-bit)**: `com.retroarch.aarch64`
- **ARM SX2 (PS2 Primary)**: `com.armsx2`
- **NetherSX2 (PS2 Fallback)**: `xyz.aethersx2.android`
- **hakuX (Original Xbox)**: `com.rfandango.haku_x`
- **PPSSPP (PSP)**: `org.ppsspp.ppsspp`
- **Azahar (3DS)**: `org.azahar_emu.azahar`
- **Vita3K (PS Vita)**: `org.vita3k.emulator`
- **Flycast (Dreamcast)**: `com.flycast.emulator`
- **Daijisho (Frontend)**: `com.magneticchen.daijishou`
- **DroidDeck (Steam Launcher)**: `com.droiddeck.launcher`
- **Tracked Native Android Ports (Tier 1)**: `io.github.thatguymcd.dkrr.preview` (DKR-R), `com.fexed.spacecadetpinball`, `org.stjr.srb2`, `org.eukaryot.sonic3air`, `com.apotris.android`, `com.izzy.kart`, `com.starship.android`, `com.perfectdark.port`, `com.dishii.soh`, `com.dishii.mm`, `com.dishii.zelda3`, `com.dishii.banjo` (BanjoRecomp)
- **Additional Frontends / Tools**: `com.magneticstarlight.beacon` (Beacon), `org.mupen64plusae.v3.fzurita` (Mupen64Plus FZ)

---

## 4. Package Update Parity & Obtainium Sync

1. **Tier 1 — Google Play Store** (`installer=com.android.vending`): Dolphin, DuckStation.
2. **Tier 2 — Obtainium (`dev.imranr.obtainium`)**:
   - Add new non-Play-Store APKs to `configs/rp5_master_obtainium.json` and `dmillerzx/Obtainium-Emulation-Pack`.
   - Force-stop `dev.imranr.obtainium` and push `<pkg>.json` directly to `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/`, then verify `consecutiveFailedChecks == 0` and matching `installedVersion`.
   - **Surgical Live-Sync Guard**: Before pushing to `app_data/`, inspect existing on-device JSONs and `pm list packages`. Live RP5 `app_data/*.json` entries are often newer than `configs/rp5_master_obtainium.json`; never bulk-overwrite healthy (`consecutiveFailedChecks == 0`) device entries or inject `app_data/*.json` for packages not installed on RP5. Refresh `/sdcard/Download/rp5_master_obtainium.json` with the full catalog, and push only the target installed `<pkg>.json` populated in Obtainium's live schema (GitHub API asset URL, `releaseDate` in µs, `consecutiveFailedChecks: 0`)—this completes over ADB without waking the OLED.
   - Never run `scripts/sync_obtainium_master.py` with `--force` unless `configs/obtainium_export.json` is freshly exported from the device.
3. **Tier 3 — Weekly Check Fallback (Last Resort)**:
   - Apps without trackable Play Store or standalone GitHub/HTML APK feeds (`org.es_de.frontend`, `dev.net64.paperboat`, `com.sunjaycy.goldeneye`, `com.izzyagamer.sm64alo`, `com.unofficial.balatro`, `com.decomp.rsdkv5`, `com.companyname.AM2RWrapper`, `org.godotengine.rockmanx816bitdemakemod`, `com.example.megamanxregenesis`, `eu.pokemmo.client`) are checked weekly and promoted to Obtainium if upstream begins publishing compatible APKs.
4. **Signing-Key Rotation & Obtainium Parity**:
   - Pull `/sdcard/Android/data/<pkg>/files/` locally -> `adb uninstall <pkg>` -> `adb install <new.apk>` -> push `files/` back -> update `installedVersion` in Obtainium `app_data/`.
   - **Official Upstream Signing Over Custom-Icon Repacks**: Prefer official upstream release APKs over custom-icon repacked APKs for Obtainium-tracked apps (e.g., `org.gbarecomp.fftarecomp`) so signing-certificate mismatches do not block automatic Obtainium updates.
   - **Post-Reinstall Launcher Reconfiguration**: Uninstalling an app to resolve a signing-certificate mismatch wipes internal `SharedPreferences` even when `/sdcard/Android/data/<pkg>/files/` is restored. Always re-launch the reinstalled app and use UI automation (`scripts/android_ui.py`) to re-select its ROM/ISO and launcher options (e.g., FFTA GBA ROM + `Skip this screen on launch`, SSX 3 `.iso` extraction) before sleeping the device.
   - **Tag-vs-OS `versionName` Mismatch Loops**: When a GitHub release tag has a prefix (e.g., `android-v0.1.13` or `v2.3`) that differs from the APK's `versionName` (`0.1.13` / `2.3`), set `"versionExtractionRegEx": "([0-9]+\\.[0-9]+(?:\\.[0-9]+)?)"` in both `configs/rp5_master_obtainium.json` and `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/<pkg>.json` so Obtainium compares matching version strings.
