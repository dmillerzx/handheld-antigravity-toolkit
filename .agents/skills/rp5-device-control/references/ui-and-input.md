# OLED Sleep, UIAutomator, Evdev & Focus Guardrails

## 1. OLED Display Sleep Management (Burn-in Prevention)

The Retroid Pocket 5 features a 5.5-inch 1080p AMOLED display. To prevent burn-in, the screen must always be powered down when work finishes or when waiting on user input.

### Check Screen State:
```powershell
.\platform-tools\adb.exe -s <SERIAL> shell "dumpsys power | grep -E 'mHoldingDisplay|mWakefulness'"
```
* **Asleep / Safe**: `mWakefulness=Dozing` or `mWakefulness=Asleep`, and `mHoldingDisplaySuspendBlocker=false`.
* **Awake**: `mHoldingDisplaySuspendBlocker=true`.

### Power Down the Screen:
```powershell
.\platform-tools\adb.exe -s <SERIAL> shell "input keyevent 26"
```
Always verify with `dumpsys power` that `mHoldingDisplaySuspendBlocker=false`.

---

## 2. Deterministic Android UI Automation (`scripts/android_ui.py`)

Do not guess pixel coordinates. Use `scripts/android_ui.py` to parse UIAutomator XML hierarchies and calculate exact bounding-box centroids:

```powershell
# 1. Dump visible hierarchy with text, IDs, and bounding boxes
python scripts/android_ui.py --dump

# 2. Click elements by exact text or substring
python scripts/android_ui.py --click-text "Play Steam"
python scripts/android_ui.py --click-contains "Compatibility"

# 3. Deterministically pick files in Android DocumentsUI / SAF pickers
python scripts/android_ui.py --select-file "oot.otr"

# 4. Tap specific centroid and immediately re-dump hierarchy
python scripts/android_ui.py --tap-and-dump 500 500
```

- **Python Import Note**: `AndroidUIAutomator.find_all(...)` invokes `dump_hierarchy()` internally with keyword filters; when scanning an already-dumped XML `root`, use `[UIElement(n) for n in root.iter("node")]`.
- **PowerShell Multi-Line Execution**: When running custom UI-automation scripts from PowerShell 5.1, write a temporary `.py` script (and run `python -u <script>.py`) rather than inline `python -c "..."` strings containing `|` or nested quotes.
- **PowerShell `adb shell` Quoting**: Avoid multiline PowerShell here-strings containing `$(...)` or nested double quotes passed directly to `adb shell` (causes `syntax error: unexpected '('` or `no closing quote` in Android `sh`). Use simple single-quoted one-liners chained with `;` in PowerShell instead.
- **PowerShell 5.1 `adb shell` Regex Alternation Hang (`grep -E "A|B"`):** PowerShell 5.1 strips inner double quotes when marshalling arguments to `adb.exe`, turning `adb shell 'grep -E "A|B" /path/log'` into `grep -E A | B /path/log` inside Android `sh` — causing `grep -E A` to block forever on `stdin` while `B` fails with `inaccessible or not found`. Never pass regex `|` alternation inside `adb shell`; pipe raw output into local PowerShell `Select-String` instead:
  ```powershell
  .\platform-tools\adb.exe -s <SERIAL> shell 'cat /sdcard/.../app.log' | Select-String -Pattern 'ABI|XMV|fault|ERROR|FATAL'
  .\platform-tools\adb.exe -s <SERIAL> shell 'dumpsys power' | Select-String -Pattern 'mWakefulness=|mHoldingDisplaySuspendBlocker='
  ```
- **Hyphenated / Spaced Remote Paths in `adb shell` (PS 5.1):** PowerShell 5.1 strips inner double quotes when passing arguments to `adb.exe`, turning filenames containing spaces and hyphens (e.g., `Mario Kart Wii Deluxe X -Blue Edition-.wbfs`) into bogus flags (`rm: Unknown option 'Blue'`). Always pass `--` and wrap the remote path in single quotes inside double quotes:
  ```powershell
  .\platform-tools\adb.exe -s <SERIAL> shell rm -f -- "'/storage/<SD_ID>/ROMs/wii/Mario Kart Wii Deluxe X -Blue Edition-.wbfs'"
  ```
  (Or pass the full shell command via a Python `subprocess.run` list.)
- **Multi-Table PowerShell 5.1 Output:** Chaining multiple `Select-Object` calls in one PowerShell command suppresses subsequent tables when column schemas differ. Pipe each table through `Format-Table -AutoSize | Out-String | Write-Host`.
- **Binary Screenshot Capture in PowerShell 5.1**: Never use `adb exec-out screencap -p > shot.png` — PowerShell 5.1 redirects stdout as UTF-16LE and corrupts the PNG. Capture to device storage and pull instead:
  ```powershell
  adb -s <SERIAL> shell "screencap -p /data/local/tmp/shot.png"; adb -s <SERIAL> pull /data/local/tmp/shot.png <local_path>
  ```
  (Or capture directly in Python without device temp files via `Path(out).write_bytes(subprocess.check_output([adb, "-s", serial, "exec-out", "screencap", "-p"]))`.)
- **`adb reverse` / `adb forward` Are TCP/Unix-Only (No UDP)**: Never try to tunnel Android<->PC UDP traffic (System Link / XLink Kai) over `adb reverse`. Use direct Wi-Fi LAN UDP relays instead, and on Windows disable `SIO_UDP_CONNRESET` (`sock.ioctl(0x9800000C, False)`) to prevent `WSAECONNRESET` (`10054`) on `recvfrom()` (see `directxbox-recomp/references/runtime-and-uwp.md`).
- **`uiautomator dump` ScrollView Viewport Limit**: `uiautomator dump` only emits nodes currently materialized within the visible viewport; scroll down first when verifying bottom-of-page controls in long `ScrollView` layouts (e.g., `SetupActivity`).
- **Screen Recording Frame Extraction Fallback (Windows-Safe Pull + Contact Sheet & FPS Strip)**:
  - **Colon-free pull path**: RP5 screen recordings in `/sdcard/Movies/` include colons (`HH:MM:SS.mp4`), which fail on Windows NTFS. Always pull each clip to an explicit colon-free filename (e.g., `clip_163951.mp4`) inside the session `scratch/` folder.
  - **OpenCV + PIL triage** (when `read_file` reports `[video ...; omitted: unavailable]` and `ffmpeg`/`ffprobe` are absent): extract (1) a 4×4 full-frame **contact sheet** with timestamp labels (scenes, particles, respawns, skyboxes, seams) and (2) a **0.5s zoomed top-left FPS overlay strip** (top `8%` height × left `35%` width) to pinpoint transient dips to the half-second, then inspect both PNGs with `read_file`.
  - **Retroid Sidebar False Positive**: A thin ~1px vertical white line along the far-right edge of full-screen RP5 screenshots is the Retroid Floating Icon handle, not a rendering seam.

---

## 3. Container & Gamescope Input: Kernel Evdev Injection

Inside containerized environments (DroidDeck, Steam Big Picture, Wine/Proton, Gamescope, Xwayland), standard Android `input tap` commands often fail to reach game surfaces. Use direct Linux kernel input injection via the RP5's controller event node:

* **Input Node**: `/dev/input/event8` (`Xbox Wireless Controller`)
* **Button A (South / Confirm)**:
  ```bash
  sendevent /dev/input/event8 1 304 1; sendevent /dev/input/event8 0 0 0; sleep 0.15; sendevent /dev/input/event8 1 304 0; sendevent /dev/input/event8 0 0 0
  ```
* **Button B (East / Back)**:
  ```bash
  sendevent /dev/input/event8 1 305 1; sendevent /dev/input/event8 0 0 0; sleep 0.15; sendevent /dev/input/event8 1 305 0; sendevent /dev/input/event8 0 0 0
  ```
* **D-Pad Left**:
  ```bash
  sendevent /dev/input/event8 3 16 -1; sendevent /dev/input/event8 0 0 0; sleep 0.1; sendevent /dev/input/event8 3 16 0; sendevent /dev/input/event8 0 0 0
  ```
* **D-Pad Right**:
  ```bash
  sendevent /dev/input/event8 3 16 1; sendevent /dev/input/event8 0 0 0; sleep 0.1; sendevent /dev/input/event8 3 16 0; sendevent /dev/input/event8 0 0 0
  ```
* **D-Pad Down**:
  ```bash
  sendevent /dev/input/event8 3 17 1; sendevent /dev/input/event8 0 0 0; sleep 0.1; sendevent /dev/input/event8 3 17 0; sendevent /dev/input/event8 0 0 0
  ```
* **D-Pad Up**:
  ```bash
  sendevent /dev/input/event8 3 17 -1; sendevent /dev/input/event8 0 0 0; sleep 0.1; sendevent /dev/input/event8 3 17 0; sendevent /dev/input/event8 0 0 0
  ```
* **Left Stick Cursor Navigation (`ABS_Y`)**: For ports whose menus use a stick-driven cursor (e.g., GoldenEye 007) where `ABS_HAT0Y` (`3 17`) and `BTN_DPAD_DOWN` (`1 545`) are ignored:
  ```bash
  sendevent /dev/input/event8 3 1 25000; sendevent /dev/input/event8 0 0 0; sleep 0.25; sendevent /dev/input/event8 3 1 0; sendevent /dev/input/event8 0 0 0
  ```
* **Right Stick Axes (`/dev/input/event8`)**: RP5 maps Right Stick X to `ABS_Z` (`3 2`, `-32767..32767`) and Right Stick Y to `ABS_RZ` (`3 5`, `-32767..32767`) — **not** `ABS_RX`/`ABS_RY` (`3 3`/`3 4`). Always confirm with `getevent -p /dev/input/event8` if unsure.
* **Start Button Pitfall**: Raw `sendevent /dev/input/event8 1 315` can trigger Android's Recents switcher if the OS launcher/shell intercepts it; prefer `input keyevent 108` (`KEYCODE_BUTTON_START`) when targeting standard Android UIs. However, SDL2/native ports (e.g., `com.blacklabelhq.sotn`) may ignore `input keyevent 108`/`96` on their game surface — when the game activity already has focus, use direct `evdev` injection (`sendevent /dev/input/event8 1 315 1` + `0 0 0` sync) for Start and `1 304` for A/Cross.
* **Analog Triggers (`ABS_GAS` / `ABS_BRAKE`)**: For racing ports where `RT`/`LT` control throttle/brake (e.g., `OutRun 2006`), inject `sendevent /dev/input/event8 3 9 32767` (gas) and `3 10 32767` (brake), resetting to `0` when done.
* **Do Not Chase Multi-Stage Gameplay via Blind `sendevent` Loops:** Reserve `sendevent` / `input keyevent` automation for deterministic menus, launcher selection, and first-screen boot sanity checks. Never burn turns driving live 3D levels or racing stages blindly to trigger mid-match bugs (`Stage 2` scripts, mid-combat `.d3dcap` explosions); arm diagnostics/capture and ask the user for a brief human-in-the-loop playtest instead.
* **Stop After 2 Failed `sendevent` / Capture Attempts:** If a menu tap does not advance the screen (verified via `screencap`) or randomized level spawns keep placing the player indoors/off-target after **2 attempts**, stop immediately. Do not launch a 3rd cold-boot `.d3dcap` or camera-sweep loop — inspect existing captures/logs or ask the user to position the game.

---

## 4. Frontend Launch & Dynamic Linker Diagnostics

When a title launched from ES-DE results in an immediate black screen or drops back to the frontend:

1. **Query Linker & App Activity Logs Immediately**:
   ```powershell
   adb -s <serial> shell "logcat -d | grep -iE 'RetroActivity|linker|dlopen|fatal|signal 11' | tail -n 40"
   ```

2. **Diagnose Missing vs. Inaccessible Core**:
   * `dlopen failed: library ".../cores/<core>.so" not found`: The core has not been downloaded inside RetroArch's internal storage (`/data/user/0/com.retroarch.aarch64/cores/`). Direct the user to **Online Updater ➔ Core Downloader** inside RetroArch.
   * `dlopen failed: library ... is not accessible for the namespace: [name="classloader-namespace"]`: ES-DE or an intent passed a path pointing to external storage (`/sdcard/` or `/storage/<SD_ID>/`). The core path in `es_systems.xml` must point to `/data/user/0/com.retroarch.aarch64/cores/<core>.so` and the binary must be installed via RetroArch's internal downloader.

---

## 5. Flutter Accessibility Limitations & Android DocumentsUI SAF Selection

### A. The Flutter SurfaceView `null root node` Phenomenon
Flutter-based Android applications (such as Obtainium `dev.imranr.obtainium`) render their entire UI via Skia/Impeller onto a single hardware `SurfaceView`.
- **UIAutomator Limitation**: Running `uiautomator dump` or `python scripts/android_ui.py --dump` frequently returns:
  ```text
  ERROR: null root node returned by UiTestAutomationBridge
  ```
  This occurs because Flutter does not populate native Android `AccessibilityNodeInfo` trees unless an assistive service (like TalkBack) is active or specific semantic flags are enabled.
- **Deterministic Workaround**:
  1. Do not loop or block waiting for an XML hierarchy dump in Flutter apps.
  2. Use calibrated physical coordinate taps (`input tap X Y`) or hardware navigation keys:
     - Settings gear: `input tap 1010 140`
     - Floating Action Button / Add: `input tap 980 980`
     - Menu items: use `input keyevent 20` (DPAD_DOWN) and `input keyevent 66` (ENTER).
- **Obtainium (`dev.imranr.obtainium`) App Registration & UI Refresh**:
  1. Update `configs/rp5_master_obtainium.json`, force-stop `dev.imranr.obtainium`, and push `<packageId>.json` to `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/`.
  2. Wake the display (`input keyevent 224`), launch Obtainium (`monkey -p dev.imranr.obtainium -c android.intent.category.LAUNCHER 1`), and swipe down (`input swipe 500 300 500 900 300`) to trigger GitHub release resolution in the UI.
  3. Verify `latestVersion`, `apkUrls`, and `consecutiveFailedChecks: 0` in the on-device JSON, then put the OLED display back to sleep (`mWakefulness=Dozing`).
  4. **Post-Reinstall Parity & BOM-Free UTF-8 (PS 5.1):** After uninstalling/reinstalling for a signing-cert mismatch, Obtainium retains `"installedVersion": null` even when `latestVersion` matches. Force-stop Obtainium, patch `installedVersion` locally, and write **BOM-free** UTF-8 via `[System.IO.File]::WriteAllText($path, $raw.TrimStart([char]0xFEFF), (New-Object System.Text.UTF8Encoding($false)))` (never `Set-Content -Encoding UTF8` in PowerShell 5.1, which prepends a BOM that can break Dart/Flutter JSON parsing). Verify fields by piping `adb shell "cat ..."` into local `python -c "import sys,json; d=json.loads(sys.stdin.read()); print({k:d.get(k) for k in ['id','url','installedVersion','latestVersion','consecutiveFailedChecks']})"` rather than escaped `grep -o` regexes inside `adb shell`.

### B. DocumentsUI (SAF) MediaStore Indexing Gate
When automating import/export operations that launch the Android Storage Access Framework picker (`com.google.android.documentsui`):
1. **Pushing Files via ADB**: Files pushed directly to `/sdcard/Download/` or `/storage/<SD_ID>/Downloads/` are invisible to DocumentsUI search queries and "Recent" views until indexed by the Android MediaStore.
2. **Deterministic MediaScanner Broadcast**: Immediately after pushing files intended for SAF file pickers, invoke:
   ```powershell
   adb -s <serial> shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file:///sdcard/Download/<file>"
   ```
3. **DocumentsUI Keyboard/DPAD Navigation**:
   - Focus the file list or search bar using `input keyevent 20` (DPAD_DOWN).
   - Confirm selection using `input keyevent 66` (ENTER) or tap the prominent "USE THIS FOLDER" / "SELECT" button.
   - If importing into Obtainium, pre-synchronizing existing export files located in canonical paths (e.g. `/storage/<SD_ID>/Downloads/obtainium-export.json`) ensures deterministic 1-click restoration.
4. **Search Input Escaping & Match Selection Pitfalls**:
   - Android `input text` is executed via `sh` and fails on unescaped shell metacharacters like `(` and `)` (e.g. `Golden Sun (USA).gba`). Search with an alphanumeric substring (e.g. `Golden`, `ffta_usa`, `dk64.z64`) instead.
   - `scripts/android_ui.py --select-file` can occasionally match and tap `com.android.documentsui:id/search_src_text` if the query equals the filename. If focus remains in `PickActivity`, run `--dump` and tap the target `dir_list` item bounds directly. Because DocumentsUI `Recent` search does not index MicroSD `ROMs/`, browse `Show roots` -> `<SD label>` (e.g. `RP5`) -> `ROMs/` directly when picking ROM/ISO files.

---

## 7. Deterministic App Launch & Focus Preflight Invariant

When authoring or executing ADB UI automation scripts:

1. **Resolve Full Component Name**:
   Never assume shorthand dot notation (`am start -n <pkg>/.<Activity>`) succeeds when `applicationId` differs from the compiled Java class (e.g. preview, dev, or custom flavor builds). Note that `adb shell am start` returns exit code `0` even when Android prints `Error type 3: Activity class ... does not exist` — always verify PID / `mFocusedApp` instead of trusting `$LASTEXITCODE`. Query the exact registered activity name via:
   ```bash
   adb shell "dumpsys package <package_name> | grep -E 'ActivityResolverTable|filter' -A 2"
   ```

2. **Mandatory Focus Preflight Assertion**:
   Always assert foreground focus before sending controller inputs or taking verification screenshots to eliminate false-positive test passes on stale background apps. Check `mFocusedApp` alongside `mCurrentFocus` because the Retroid Floating Sidebar (`com.rp.settings`) can hold `mCurrentFocus` while the target game is active in `mFocusedApp` and receiving kernel `evdev` input:
   ```python
   def launch_and_verify_focus(package, component, timeout=5):
       run_adb(["shell", f"am start -n {component}"])
       start = time.time()
       while time.time() - start < timeout:
           focus = run_adb(["shell", "dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'"]).stdout
           if package in focus:
               return True
           time.sleep(0.5)
       raise RuntimeError(f"FATAL: Target app {package} failed to take foreground focus! Current: {focus.strip()}")
   ```

3. **Live Gameplay, Visual & Settings Round-Trip QA Gate**:
   - **Force-Stop Conflicting Ports First**: Before launching the target port, `am force-stop` any other active port so a background game cannot intercept `evdev` inputs or screenshots.
   - **Verify Active Gameplay (Not Just Title/File Select)**: Advance past menus into an actual gameplay scene/overlay (confirm via runtime logs, e.g. `st0`/`no3` in `sotn.log` or `[graphics][performance]` in `runtime.log`), inject real `evdev` gameplay inputs, and capture + visually inspect a screenshot (`screencap -p`).
   - **Settings Round-Trip Without Exiting**: Open the in-game menu/settings (`Back` / `Select+Start` / `R3`), navigate into a submenu (e.g., `Quality of life` / `Display`), return (`Back` -> `Close`), and verify the game resumes cleanly with zero crashes in `logcat`.
   - **1080p60 Frame-Time & Cache Check**: Verify frame-time/slow-stretch telemetry (`runtime.log` `p50/p95/p99`, `outrun2006.log` `[ps5-frame]` / `[vk-cache]`, or `SSX3` `VKR_PROF_MS=16` + `RECOMP_PERF_SLOW_FPS=58`) and optimize at `1080p` rather than suggesting resolution drops.

---

## 8. Display Orientation Lock & Accidental Quick-Tile Stripping

The Retroid Pocket 5 uses a native 1080x1920 (portrait) AMOLED panel mounted in landscape orientation (`persist.panel.orientation: 90`). When system auto-rotate is active, any slight physical tilt flips the device into portrait.

### Root Cause of Accidental Rotation
In stock Retroid OS, the `rotation` quick settings tile sits at index 9 in `sysui_qs_tiles`. Whenever users swipe down the notification shade to adjust brightness, volume, or Wi-Fi, accidental contact frequently toggles auto-rotate back on.

### Deterministic Mitigation & Fix
1. **Strip the Volatile Quick Tile**:
   Remove `rotation` from the active Quick Settings layout so it cannot be triggered from the pull-down shade:
   ```bash
   adb shell "settings put secure sysui_qs_tiles '$(settings get secure sysui_qs_tiles | sed \"s/,rotation//\")'"
   ```
2. **Enforce Landscape Orientation**:
   ```bash
   adb shell "settings put system accelerometer_rotation 0"
   adb shell "settings put system user_rotation 1"
   ```
   *(Note: On the RP5 display panel, `user_rotation 1` is 90° Landscape; `user_rotation 0` is Portrait).*

---

## 9. Android Back Key (`KEYCODE_BACK`) vs. Native Game Surface Lifecycle Guardrail

When automating native Android games, ports (Vulkan/SDL2), or emulators:
- **Never blindly issue `adb shell input keyevent 4` (KEYCODE_BACK)** to dismiss transient OS dialogs (such as "Use USB for").
- If the target game activity already has focus (`mCurrentFocus`), `KEYCODE_BACK` triggers `Activity.onBackPressed()`. This signals the Activity to tear down its surface, resulting in:
  ```text
  BufferQueueProducer: dequeueBuffer: BufferQueue has been abandoned
  vulkan: dequeueBuffer failed: No such device (-19)
  ```
- **Safe Dialog Dismissal Workflow**:
  1. Inspect focus: `adb shell "dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'"`
  2. Use `python scripts/android_ui.py --click-text "CANCEL"` or tap outside the dialog bounding box.
  3. Never send keyevent 4 when the game activity is `mCurrentFocus`.

---

## 10. Motion, FMV & Transition QA via `screenrecord`

Static `screencap` checks miss transient graphical issues such as FMV corruption, cross-buffer vertical stripes, fade-box clipping, and room-transition glitches.

1. **Record Gameplay & Transitions**:
   ```powershell
   adb -s <serial> shell "screenrecord --time-limit 15 /sdcard/qa_clip.mp4"
   adb -s <serial> pull /sdcard/qa_clip.mp4 <scratch_dir>\qa_clip.mp4
   ```
2. **Inspect Video (or Contact-Sheet Fallback)**: Read the pulled `.mp4` with `read_file` to verify FMVs, fades, widescreen edges, and camera transitions in motion. If `read_file` returns `omitted: unavailable`, fall back to the OpenCV/PIL contact sheet + 0.5s FPS-strip workflow in §2.
3. **Cleanup**: Delete `/sdcard/*.mp4` and verify `mWakefulness=Dozing` (`mHoldingDisplaySuspendBlocker=false`) before concluding.

---

## 11. Obtainium v1.7+ Flutter UI & Update Health Automation

1. **CLI Flag & Gboard Extract Mode**:
   - Invoke `python scripts/android_ui.py --serial <SERIAL> --dump --screencap <path>` (`--dump` is a flag, not positional).
   - When editing Flutter text fields in landscape (`Filter links by regex`), Gboard opens in fullscreen extract mode: clear with `KEYCODE_MOVE_END` (`123`) + `KEYCODE_DEL` (`67`) loops, type via `input text` (escape `\` as `\\`), and tap `DONE` before navigating back.
2. **Resilient APK Regex & Update Health Triage**:
   - Prefer `\.apk$` in `apkFilterRegEx` (both on-device and in `configs/rp5_master_obtainium.json`) so renamed release APKs are not skipped by `fallbackToOlderReleases`.
   - Obtainium v1.7.0+ **Settings -> Update health** flags repos >180 days without a release (`No update detected recently`). If stable ports show false-positive `⚠️` icons, set the two age sliders (*latest release older than* and *not updated in*) to **Disabled** while keeping failed-check, archived-source, and hidden-release alerts enabled.

---

## 12. PowerShell Binary Screencap & Sustained Gameplay Verification

1. **Never Pipe `adb exec-out` Through `>` in PowerShell 5.1**:
   - Windows PowerShell `>` encodes stdout as UTF-16LE and corrupts binary PNGs. Always capture to device storage and pull:
     ```powershell
     adb -s <serial> shell "screencap -p /sdcard/cap.png"
     adb -s <serial> pull /sdcard/cap.png scratch\cap.png
     adb -s <serial> shell "rm /sdcard/cap.png"
     ```
2. **Verify Active Gameplay State (`mode=16`), Not Menus**:
   - Never report gameplay FPS or input verification from menu or car-select logs. Confirm `mode=16` in `outrun2006.log`, run a sustained live-input drive (e.g., 60s via `python -u` script rather than inline quoted `adb shell` strings), and inspect pulled screenshots before concluding.
3. **PowerShell 5.1 SHA-256 & `apksigner` Paths:**
   - If `Get-FileHash` is unavailable in the PowerShell 5.1 session, verify release APK digests with `certutil -hashfile <apk_path> SHA256`.
   - Check `C:\Android\Sdk\build-tools` (not only `$env:LOCALAPPDATA\Android\Sdk\build-tools`) when locating `apksigner.bat` to inspect APK signing certificates.
   - Set `$env:JAVA_HOME = 'C:\Program Files\Microsoft\jdk-17.0.21.102-hotspot'` before invoking `apksigner.bat` (the default shell `JAVA_HOME` points to a stale JDK path), and avoid piping `apksigner verify` into `Select-Object -First` when checking `$?`/`$LASTEXITCODE` (early pipe close flips exit status).

---

## 13. Storage Audits & DroidDeck Cache Reset

1. **Android `toybox sort` Storage Audits**:
   - `sort -hr` is unsupported on Android's `toybox` shell (`sort: Unknown option 'hr'`). Use `du -sk <path>/* 2>/dev/null | sort -nr` instead.
   - Run large MicroSD (`ROMs/`) `du -sk` scans in a separate command with an extended timeout rather than chaining with internal `/sdcard/` scans.
2. **Clearing Stale DroidDeck (`com.droiddeck.launcher`) Library Entries**:
   - DroidDeck caches game entries and Proton/Steam data (~12 GB) in `/data/user/0/com.droiddeck.launcher/` even after game files are removed from `/storage/<SD_ID>/Games/Steam/steamapps/common/`.
   - Back up `/sdcard/Android/data/com.droiddeck.launcher/files/` (`config.json`, `settings.json`, `driver-setup.txt`) before running `pm clear com.droiddeck.launcher`, then restore those files and remove the temporary backup.
3. **Unviewed Recording / Screenshot Purge Guardrail**:
   - Before purging "all but the most recent" recordings or screenshots, list timestamps first (`ls -lht /sdcard/Movies/ /sdcard/Pictures/Screenshots/`) and keep any brand-new clips from the current session that have **not** yet been inspected. Report counts, sizes, and kept filenames before deleting.





