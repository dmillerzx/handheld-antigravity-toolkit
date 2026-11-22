# Original Xbox (hakuX) & Xbox Series X Dev Mode

## 10. Original Microsoft Xbox (hakuX) ROM Packaging & XDVDFS Deployment Standard

### A. Architectural Boundary & Disc Geometry
- **Emulator Core**: `hakuX` (`com.rfandango.haku_x`) is a high-level reimplementation of the Xbox kernel drawing to Vulkan with an integrated x86 FEX JIT. It requires **no BIOS, MCPX ROM, or hard disk image**.
- **Block-Level Disc Mount**: hakuX mounts games as block-level disk images reading the proprietary Xbox DVD File System (XDVDFS).
- **Why Raw `.7z` or Extracted Folders Fail**:
  1. Loose folder structures containing `default.xbe` cannot be mounted by hakuX's virtual disc drive and are ignored by ES-DE's Xbox system dispatch.
  2. Raw `.7z` archives cannot be decompressed into RAM dynamically on mobile devices without causing severe out-of-memory crashes.

### B. Sector-Aligned XDVDFS Packaging (`extract-xiso`)
Transform extracted game folders containing `default.xbe` into sector-aligned XDVDFS `.iso` images using `extract-xiso`:
```powershell
extract-xiso.exe -c "<path_to_game_folder_with_default.xbe>" "<output_name>.iso"
```

### C. Compression Economics: Trimmed XISO vs. 1:1 Redump vs. CSO/ZSO
1. **1:1 Redump DVD-9 Dumps**: Fixed at **7.28 GiB (7.48 GB)** per game due to zero-padding, layer-break padding, and the outer DVD-Video partition. An 11-game library consumes **80.17 GiB (86.08 GB)**.
2. **Trimmed XDVDFS `.iso` (Community Standard)**: Strips all dummy padding and video security partitions, retaining only active game sectors. The same 11 games consume **17.55 GiB (18.84 GB)** — a **78.1% space reduction** (62.62 GiB saved).
3. **Why We Lead with Uncompressed Trimmed XISO Over CSO/ZSO**:
   - **Zero CPU Decompression Overhead**: Raw DMA reads from MicroSD have 0% CPU cost, reserving 100% of the Snapdragon 865's CPU cycles for FEX x86 JIT translation and game logic.
   - **Eliminates Asset Streaming Stutter**: Real-time decompression of `.cso` (Deflate) or `.zso` (LZ4) blocks causes micro-stutter and audio crackling during streaming in open-world/racing titles (*OutRun 2006*, *Crazy Taxi 3*, *Castlevania*).
   - **Emulator Maturity**: Early-stage emulators (hakuX v1.2.x) are most stable against uncompressed sector offsets. Reserve CSO/ZSO only when card capacity is critically depleted (< 15 GB free).

### D. Automated Pipeline Tooling (`scripts/deploy_xbox_roms.py`)
Use `scripts/deploy_xbox_roms.py` to automate unpacking `.7z`, locating `default.xbe`, building XDVDFS `.iso`, deploying to `/storage/<SD_ID>/ROMs/xbox/`, and scrubbing scratch files. Always dynamically detect device serial and SD card UUID to satisfy privacy and portability constraints.

### E. ES-DE Launch Dispatch & SAF Intent Token Standards (`%DATA%=%ROMSAF%`)
- **Canonical Custom Systems Location**: Deploy to `/sdcard/ES-DE/custom_systems/es_systems.xml` (internal) and `/storage/<SD_ID>/ES-DE/custom_systems/es_systems.xml` (MicroSD).
- **XML Schema Strictness**: ES-DE parses `es_systems.xml` strictly on startup; any unclosed tag or syntax error causes an immediate fatal crash on launch. Validate XML with `python -c "import xml.etree.ElementTree as ET; ET.parse('configs/es_systems.xml')"` before pushing.
- **Intent Binding Syntax**:
  ```xml
  <system>
      <name>xbox</name>
      <fullname>Microsoft Xbox</fullname>
      <path>%ROMPATH%/xbox</path>
      <extension>.iso .ISO .xiso .XISO</extension>
      <platform>xbox</platform>
      <theme>xbox</theme>
      <command label="hakuX (Standalone)">%EMULATOR_HAKUX% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%</command>
      <command label="hakuX Direct (Standalone)">%EMULATOR_HAKUX% %ACTION%=android.intent.action.VIEW %DATA%=%ROM%</command>
  </system>
  ```
  - **Android Scoped Storage (SAF)**: Android 11+ prevents external applications from reading raw storage paths (`%ROM%`). ES-DE generates a Content URI with read permissions via `%ROMSAF%` mapped into `%DATA%`.

### F. Xbox Aspect Ratio Architecture & Screen Format Standards (Crazy Taxi 3 Case Study)
- **Two-Tier Geometry Control**: Xbox display aspect ratio is controlled by console EEPROM `Screen Format` (`Normal` 4:3 vs `Wide screen` 16:9 anamorphic) and game engine capabilities.
- **Non-Widescreen Titles**: Games coded strictly for 4:3 (e.g. *Crazy Taxi 3: High Roller*, *Jet Set Radio Future* v1) do not inspect or support 16:9 flags.
  - When hakuX's **Screen Format** is set to `Wide screen` and **Aspect Ratio** is set to `Auto`, hakuX treats the output as 16:9, causing horizontal stretching across the 16:9 display.
  - **Pillarboxing Standard**: For 4:3-only titles, set hakuX global **`Aspect Ratio` = `4:3`** (or change `Screen Format` to `Normal`). Setting `Aspect Ratio: 4:3` forces clean 1:1 circular pillarboxing (black sidebars) with undistorted HUD and geometry.
- **hakuX Per-Game Override Scope**: Reverse engineering of `libhaku.so` (`gameOverrides` / `per_game_settings`) shows that hakuX v1.2.x only supports per-game overrides for `render_scale`, `upscale_filter`, and `driver`. Aspect ratio and screen format are global emulator settings.

### G. Retroid Pocket 5 Hall Effect Analog Stick Deadband Standards
- **Sensor Mechanics**: The RP5 features Hall effect magnetic analog joysticks. While immune to physical wear and drift, magnetic zero-point sensing produces microscopic resting electrical variance (±3-5%).
- **Micro-Input Elimination**: Without software deadbands, this resting variance causes character creeping, unintentional sprinting, or menu drift.
- **Standardized Deadbands**:
  - **Dolphin**: `Main Stick/Dead Zone = 10.0` and `C-Stick/Dead Zone = 10.0` in `GCPadNew.ini`.
  - **ARM SX2**: `Deadzone = 0.06` with `AxisScale = 1.33` in `RP5r.ini` (ensures 100% diagonal travel).
  - **RetroArch**: `input_analog_deadzone = 0.10`.
  - **Native Ports**: `stick_deadzone = 6.0` to `10.0`.

---

## 18. Xbox Series X Dev Mode Emulation Drive & Decompilation Runbook (XBSX2 & Melee UWP)

When configuring external storage drives (NTFS/exFAT) shared between Windows workstations and Xbox Series X Dev Mode emulation applications (XBSX2, Dolphin UWP, Melee-UWP):

### A. Drive Letter Aliasing & Volume Health Protocol (Law 19)
1. **Drive Letter Mapping**:
   - On Xbox Series X Dev Mode, external USB storage is pinned as drive `E:\`.
   - On Windows workstations, the drive letter is dynamically assigned (`D:\`, `E:\`, etc.) based on connected devices. All portable configs referencing media or game paths on Xbox must use `E:\` (e.g. `disc "E:\\Melee\\..."`).
2. **Volume Health Pre-Flight**:
   - Always verify filesystem health prior to modifying files:
     ```powershell
     Get-Volume -DriveLetter <Drive>
     ```
   - If `OperationalStatus` is not `OK` (e.g. `NeedOfflineScanAndFix` / `Full Repair Needed`), run non-destructive repair:
     ```powershell
     Repair-Volume -DriveLetter <Drive> -OfflineScanAndFix
     ```

### B. PCSX2 / XBSX2 Multi-Pass Texture Pack Staging & Blending (Law 29)
1. **Multi-Pass Texture Architecture**:
   - In massive PS2 texture mods (*ESPN NFL 2K27*, serial `SLUS-20919`), base terrain meshes (turf, grass) are intentionally authored as solid 1-color PNGs (e.g. RGB 46, 81, 29).
   - High-resolution turf blades, yard markers, mowing patterns, and menu highlight boxes render in a secondary draw pass using semi-transparent (e.g. 20% alpha) textures.
   - If grass renders flat or menu highlights vanish, DO NOT assume the transfer was incomplete. The issue stems from emulator rasterizer and texture streaming configurations.
2. **Required Emulator Video Settings**:
   - **Blending Accuracy**: Set to `High` or `Maximum`. Low/Basic accuracy drops semi-transparent passes on multi-layer surfaces.
   - **Asynchronous Texture Loading**: Set to `Disabled (False)`. Async loading drops texture swaps during fast multi-pass transitions.
   - **Precache Textures**: Set to `Enabled (True)`. Caches replacement textures in VRAM to eliminate stutter without dropped passes.
   - **Texture Filtering**: Enforce `Bilinear (PS2)`. Never use `Bilinear (Forced)`, which causes seam and alpha bleed artifacts on tiled textures.
3. **Controller Prompt Token Staging**:
   - To deploy native Xbox Series A/B/X/Y prompts in place of DualSense prompts:
     Copy button replacement PNGs from `.mods\Controller\Xbox Series\` to:
     - `<Drive>:\PS2 Settings\Mod\textures\<SERIAL>\replacements\1Active\Xbox Series\`
     - `<Drive>:\PS2 Settings\Mod\textures\<SERIAL>\replacements\Menu\Controller\Xbox Series\`
     - `<Drive>:\PS2 Settings\Mod\textures\<SERIAL>\replacements\ZActive\Xbox Series\`
   - Delete Windows metadata (`desktop.ini`, `Thumbs.db`) from replacement folders to avoid hash lookup misfires.

### C. Super Smash Bros. Melee UWP / PC Port Configuration (Law 29)
1. **HD Texture Pack Staging**:
   - Unpack custom texture packs directly to `<Drive>:\Melee\textures\GALE01\`.
   - Ensure `<Drive>:\Melee\settings\launcher.cfg` contains:
     ```text
     custom_textures 1
     ```
2. **Circular Gate Gamepad Governance (`ucf 1`)**:
   - Authentic GameCube controllers feature physical octagonal stick gates that provide hardware tactile alignment for cardinals and diagonals.
   - Modern Xbox and PlayStation controllers feature circular gates, causing missed 1-frame dashbacks and inconsistent shield drops due to analog polling dead zones.
   - Always enforce **Universal Controller Fix** in `<Drive>:\Melee\settings\launcher.cfg`:
     ```text
     ucf 1
     ```
3. **Dolphin UWP Controller Deadbands & Analog Triggers**:
   - In `GCPadNew.ini`, configure:
     - `Dead Zone = 10.0`: Prevents micro-drift on Xbox Series wireless thumbsticks (Law 8).
     - `Triggers/Threshold = 90.0`: Ensures analog travel reliably activates light-shielding before the digital click threshold.

---

