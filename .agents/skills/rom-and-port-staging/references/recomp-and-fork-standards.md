# N64Recomp, RT64 & Downstream Fork Standards

## 7. N64Recomp & RT64 Engine Port Architecture (DKR-R / Banjo Recomp)

### A. Rendering Pipeline & TBDR Constraints
- **N64Recomp** (Mr-Wiseguy) statically recompiles N64 MIPS R4300i binaries to native C/C++.
- The graphics backend relies on **RT64** (Vulkan/D3D12), an engine built for modern PC raytracing, 60fps/uncapped interpolation, and post-processing.
- **Mobile Hardware Mismatch**: Mobile GPUs (Qualcomm Adreno 650) use Tile-Based Deferred Rendering (TBDR). RT64's render passes and constant buffer churn create memory bandwidth bottlenecks.
- **Qualcomm Stock Driver Bug**: Qualcomm's proprietary driver (`/vendor/lib64/hw/vulkan.adreno.so`) fails on RT64's SPIR-V shaders, returning `VK_NULL_HANDLE` and triggering a fatal `SIGSEGV` null pointer dereference inside `vkCmdBindPipeline`.

### B. Two-Phase Remediation Strategy
1. **Phase 1: Boot & Driver Injection**:
   - Integrate **AdrenoTools** into the Android NDK JNI wrapper to dynamically inject Mesa Turnip (`turnip_v24.3.0_R9v2.zip`), bypassing Qualcomm's broken SPIR-V compiler.
   - Patch `RT64::DisplayList::draw()` and `recompui::renderer::RT64Context` with null-checks to catch failed pipeline handles gracefully.
2. **Phase 2: Performance Profiling**:
   - Disable heavy desktop post-processing bloom/shadow passes in mobile builds.
   - Simplify descriptor set churn for TBDR architecture.

---

## 8. Downstream Handheld Fork Governance & Community Release Automation

When an upstream maintainer drops platform support (e.g. ThatGuyMcd on DKR-R Android):
1. **Maintain an `upstream` Remote**:
   - Point to the official upstream repository:
     ```powershell
     git remote add upstream <upstream_url>
     git fetch upstream --tags
     ```
2. **Continuous Upstream Synchronization**:
   - Routinely rebase or merge upstream releases/commits onto the downstream platform branch:
     ```powershell
     git rebase upstream/main # or upstream tag like Version1.0.11
     ```
   - Always verify `ahead_by: N, behind_by: 0` before cutting community releases.
3. **Android CMake Target Boundary**:
   - Never execute default `ninja -C build/android-arm64`, which attempts to compile desktop host tests (such as `DKRMipmapLoadingTests` which fails because `RenderWindow` is `ANativeWindow*` rather than `SDL_Window*`).
   - Explicitly target the Android shared library:
     ```powershell
     ninja -C build/android-arm64 DKRPortGame
     ```
     This produces `libDKR-R.so` with zero desktop test overhead.
4. **Align CMake Version Cache with Packaging**:
   - Pass `-DDKR_RELEASE_VERSION=<version>` during CMake configuration to match the version requested by packaging scripts (`Package-Android-Preview.ps1`).
5. **Automated GitHub Community Release**:
   - Handheld console users lack NDK/CMake buildchains. Build standalone APKs via packaging scripts and publish immediately to GitHub Releases:
     ```powershell
     gh release create <tag> <apk_path> --title "<title>" --notes "<notes>"
     ```
   - Always include SHA-256 checksums and controller mapping instructions in the release body.

---

## 9. N64Recomp Input Engine Mutex Law & Handheld Deadzone Tuning

### A. Single-Action Binding Exclusivity (`runtime_input.cpp`)
In N64Recomp engine input systems (`set_controller_binding`), binding an existing controller source ID to an action forcibly unbinds it from any previous action. Handheld layouts must allocate physical buttons mutually exclusively:
- **Accelerate / Gas**: RT (`1011`) [Primary] / A (`0`) [Alternate]
- **Item Fire**: LT (`1009`)
- **Drift**: RB (`10`)
- **Horn / Map Display**: LB (`9`)
- **Brake / Reverse**: X (`2`) and B (`1`)
- **Look Back**: R3 Click (`8`) and Y (`3`)

### B. Hall-Effect Stick Deadzone & Trigger Calibration
Handheld consoles like the Retroid Pocket 5 feature precision Hall-effect sticks and analog triggers. The default desktop recomp settings introduce massive deadband slop:
- **`stick_deadzone`**: Reduce from default `23.95` down to `6.0` (eliminates deadband slop without stick drift).
- **`trigger_threshold`**: Reduce down to `0.20` for hair-trigger response.
- **Config Deployment**: Deploy profile deterministically to `/sdcard/Android/data/<package>/files/config/<port>-settings.ini`.

### C. Retroid Pocket 5 Snapdragon 865 Real-World Profiling Receipt
- **Display Refresh**: Locked 60.0 FPS native 1080p (`1920x1080`).
- **GPU Frametime**: 4.65 ms (~28% of 16.66 ms budget on Adreno 650).
- **CPU Frametime**: 5.84 ms (~35% of Kryo 585 Prime core).
- **Interpolation**: RT64 motion-interpolates 30 Hz N64 simulation ticks to 60 Hz display refresh with zero judder.

---

## 11. N64 Recompilation Handheld Profile Standards (RT64 & RecompUI)

When porting, building, or configuring N64 recompiled native Android ports (such as *Banjo-Kazooie Recompiled* and *Diddy Kong Racing Recompiled*):

### A. Android Modern Handheld Presentation Baseline
Desktop defaults (original 30 FPS, 4:3 pillarboxing, 240p original resolution) cause jarring judder and black sidebars on handheld AMOLED panels. Handheld ports must apply the following presentation policy on first launch:
1. **Target Refresh Rate**: 60 FPS (`presentation_policy.hpp` / `config.cpp`). Synchronizes with the RP5's 60 Hz display, eliminating stutter.
2. **Aspect Ratio**: 16:9 Expand (`AspectRatioMode::Expand`). Renders full-width widescreen while clamping UI and 2D elements within safe 16:9 boundaries without stretching 3D geometry.
3. **Internal Resolution**: `Original 2x` (480p). Provides pixel-clean retro presentation and rock-solid 60 FPS without GPU thermal throttling on Snapdragon 865 Adreno 650.
4. **Code Architecture Boundary**: Enforce all handheld defaults under `#if defined(__ANDROID__)` preprocessor guards in engine config sources (e.g. `src/game/config.cpp` and `RecompUI/ui_config_tab_graphics.cpp`) to preserve upstream compatibility on desktop/Linux targets.

### B. Ergonomic Twin-Stick & Dual-Trigger Controls
Handheld grips require modern twin-stick conventions:
1. **Z-Trigger Multi-Binding**: Map `GameInput::Z` to both Left Trigger (ZL, axis 22/LT) and Left Shoulder (L1/LB). Handheld players frequently use L1 for precision crouch, ground pounds, and long jumps.
2. **C-Down & Right Analog Camera**: In upstream configs, L1 is frequently overloaded as C-Down. Map `GameInput::C_DOWN` strictly to the Right Analog Stick (`SDL_CONTROLLER_AXIS_RIGHTY +`), freeing L1 from conflicting actions.

### C. Obtainium Direct Download URL Standard
1. **Format Invariant**: All Obtainium manifest records in `rp5_master_obtainium.json` and on-device records (`/data/data/dev.imranr.obtainium/app_flutter/app_data/*.json`) must use public browser download URLs:
   ```text
   https://github.com/<owner>/<repo>/releases/download/<tag>/<filename>.apk
   ```
2. **Never Use GitHub REST API Asset URLs**: `https://api.github.com/repos/.../releases/assets/<id>` returns JSON metadata headers on unauthenticated GET requests, causing Obtainium to toast `"no APK found"` during batch updates.
3. **Synchronous Release Packaging**: Never publish release tags or announce updates before the APK artifact is compiled and attached to the GitHub release.

### D. Downstream Fork GitHub Actions Workflow Permissions
Forked community repositories (`dmillerzx/*`) default to read-only workflow permissions on GitHub Actions. Even if `permissions: contents: write` is declared in workflow YAMLs, release attachment fails with HTTP 403 `Resource not accessible by integration`.
- **Remediation**: Execute via GitHub CLI before triggering release builds:
  ```powershell
  gh api -X PUT /repos/<owner>/<repo>/actions/permissions/workflow -f default_workflow_permissions=write
  ```

### E. Static Binary Recompilation ROM Governance & Header Inspection Standard
1. **Base Revision Requirement**: Recompilation ports (N64Recomp, Banjo-Kazooie Recompiled, Zelda64Recomp) statically recompile specific base ROMs (e.g. NTSC-U v1.0). Alternate revisions (Rev A / v1.1) shift code offsets and fail cryptographic hash checks (`RomValidationError::IncorrectVersion`).
2. **Cartridge Header Validation**:
   - Offset `0x3B–0x3E`: 4-character ID (e.g. `NBKE` for Banjo-Kazooie, `NDRE` for DKR, `CZLE` for OOT).
   - Offset `0x3F`: Cartridge version byte (`0x00` = v1.0 / Rev 0, `0x01` = Rev A / v1.1).
   - Android wrappers must inspect byte `0x3F` on selection and display an `AlertDialog` if an unsupported revision is selected, avoiding silent returns to the menu.
3. **Zero-Touch Boot Hydration**:
   - In `Activity.onCreate()`, scan `/sdcard/Android/data/<pkg>/files/` and `/storage/*/ROMs/n64/` for authentic base ROMs (`NBKE\0`).
   - Atomically copy verified ROMs to internal storage (`data/<game_id>.z64`).
   - Ensures `recomp::is_rom_valid()` evaluates to `true` on first boot, presenting "Start Game" without file picker interaction.
4. **MicroSD Library Deduplication**:
   - Prune redundant or incompatible revisions (e.g. `Banjo-Kazooie (USA) (Rev A).z64`) from `/storage/<SD_ID>/ROMs/n64/` once the working base ROM is staged to prevent user confusion and duplicate ES-DE wheel entries.

### F. Downstream Handheld Repository Discoverability Protocol
1. **Repository Topics**: Configure comprehensive tags on GitHub via `gh repo edit --add-topic <tag>` (`retroid-pocket-5`, `snapdragon-865`, `adreno-650`, `turnip`, `vulkan`, `recompilation`, `handheld-gaming`, `ayn-odin`).
2. **Homepage Release Prominence**: Standalone APK releases must be promoted as `--latest` (`--prerelease=false`) so the release card and download badge render prominently on the repository homepage.

---

