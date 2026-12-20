# Fork Governance, AppStream Sync & Upstream CI

## 1. Governance Principles & Invariants

### A. Continuous Upstream Synchronization
- Maintain downstream branches (e.g., `main` on `dmillerzx/DKR-R`, `android` on `dmillerzx/BanjoRecomp-Android`) rebased against `upstream/main` and official release tags.
- Downstream branches must never lag behind upstream bugfixes and engine enhancements (`ahead_by: N, behind_by: 0`).
- Use fast-forward rebases or clean squashes rather than noisy merge bubbles.
- Before rebasing a working downstream release onto `upstream/main`, inspect recent `upstream/main` commit messages and feature branches (`git fetch upstream; git log --oneline -n 10 upstream/main`) to verify `upstream/main` is not in a known broken/bring-up state (e.g., boot fault) and check whether upstream already cherry-picked any pending PR commits.
- **Dry-Run Upstream Merge Triage**: Before merging a distant upstream branch, run `git merge-tree $(git merge-base HEAD upstream/<branch>) HEAD upstream/<branch>` and inspect `git diff --stat HEAD..upstream/<branch>` to spot multi-file conflict churn without dirtying the working tree.
- **No-Regression Merge & Device-Baseline Guard**: Never replace or downgrade an existing working port on the RP5 during upstream-sync testing without verifying the exact baseline `versionCode`/`versionName`/branch first (so it can be restored identically if upstream regresses). Never ship an upstream sync over downstream performance optimizations (e.g., VSH SPIR-V JIT, pipeline cache, AHB zero-copy, Early-Z/TBDR opts) without verifying FPS and boot/load times on-device.

### B. Community Standalone Release Obligation
- Handheld gaming users cannot compile C++ Android NDK projects on-device.
- Whenever upstream synchronization or a downstream platform fix completes, package standalone signed APKs (`Package-Android-Preview.ps1 -ReleaseBuild`) and publish them to GitHub Releases.
- Standardize on exactly ONE canonical release asset per architecture (e.g., `DKR-R-<version>-Android-arm64.apk` and its `.sha256`). Never upload redundant duplicate `-preview.apk` aliases, ensuring Obtainium and end users have zero ambiguity or modal prompts.
- Enforce a **single release publisher** per repository: never combine local `gh release create` uploads with a CI `softprops/action-gh-release` step triggered on `tags: [ 'v*' ]`. Otherwise CI appends a second generic `app-release.apk` signed with a different keystore, confusing users and breaking in-place upgrades. Either disable CI release-publishing steps when publishing locally, or let CI be the sole publisher using the canonical `<app>-<version>.apk` filename and consistent signing secrets.
- Attach verified SHA-256 checksums and controller mapping instructions in the release notes.

### C. Android CMake Library Target Boundary
- Never invoke default or blanket build targets in hybrid C++/Android projects.
- Default targets frequently compile desktop host unit tests (e.g. `DKRMipmapLoadingTests`), which fail on Android toolchains due to native window type mismatches.
- Always build the specific Android shared library target (e.g., `DKRPortGame` / `libDKR-R.so` or `recomp_android`).

### D. CI Host Test Flake Isolation
- Host test failures on unrelated operating systems (e.g., WebRTC socket timeouts on macOS GitHub Actions runners) must be recognized as platform-specific CI flakes.
- Never let unrelated host test flakes block Android release delivery.

### E. Downstream Fork Branch Protection Prohibition
- Never configure GitHub branch protection rules or require mandatory passing status checks on downstream maintenance forks (`dmillerzx/*`).
- Upstream test flakes on unrelated OS targets block handheld Android PR merges, and branch protection obstructs zero-friction fast-forward rebasing against upstream release tags.

### F. Pattern-Guard Baseline Indexing & Transition-Layer PR Invariant (`PG013`)
- In repositories enforcing architectural pattern guards (e.g., `scripts/pattern_guard.py` rule `PG013`), newly staged dependency or platform patches must be sorted alphabetically into `architecture/pattern-guard-baseline.txt`.
- Accompanying pull requests must be explicitly tagged with the `transition-layer` label (`gh pr edit <PR> --add-label transition-layer`) so CI diff checks accept baseline expansion.

### G. Local Python Linter Preflight (`ruff`)
- Before pushing commits modifying Python contract tests, build tools, or packaging scripts in repos enforcing automated linting, always execute `ruff check` and `ruff format --check` locally to eliminate CI turnaround cycles.

### H. Homepage Release Prominence
- Standalone community APK releases must be promoted to the official latest release (`--latest`, `--prerelease=false`) so the download card and badge render prominently on the repository homepage sidebar rather than being collapsed under tags ("Create a new release").
- Do not pass `--prerelease` to `gh release create` when the tag/title already carries `-preview` unless you intentionally want GitHub's sidebar **Latest** badge and Obtainium (default settings) to remain pinned to an older release. Always confirm with `gh release list` that the newest release holds `Latest`.

### I. Windows `Package-Android-Preview.ps1` Invocation
- Always set `$env:JAVA_HOME` to a valid installed JDK 17 directory before invoking `Package-Android-Preview.ps1`.
- Always pass **absolute paths** for `-BuildDirectory`, `-SdlSource`, `-StageDirectory`, `-Gradle`, and `-OutputDirectory`; passing a relative `-SdlSource` causes Gradle (`packaging/android`) to fail resolving `org.libsdl.app`.
- After merging upstream commits into `DKR-R`, run `python DKR-R/scripts/apply_dependency_patches.py --require-all --repair` before `cmake --build DKR-R/build/android-arm64 --target DKRPortGame --parallel` so `extern/n64-modern-runtime` and `extern/rt64` patches stay applied.
- Always pass `-VersionCode` strictly greater than the previously shipped floor (`>= 1080027` for `DKR-R`) to prevent `INSTALL_FAILED_VERSION_DOWNGRADE` on existing RP5 installs.
- Verify the packaged APK actually contains all expected `lib/arm64-v8a/*.so` libraries (e.g., via Python `zipfile`) before installing/publishing; relative `-StageDirectory` paths cause Gradle's `jniLibs.srcDirs` to silently omit `.so` files.
- For `.NET` Android ports (`SymphonyRecomp-Ultimate-Android`), delete `obj/` and `bin/` before `dotnet publish -c Release -r android-arm64`—incremental publishes after `.cs` edits can emit stale marshal tables and `UnsatisfiedLinkError` on `MainActivity.n_onCreate`.

### J. Windows PowerShell Gradle Property Passing
- Passing unquoted `-Pkey=value` to `gradlew.bat` in Windows PowerShell splits arguments at `=`, causing Gradle to treat the value as a non-existent task.
- Always pass Gradle project properties via environment variables (`$env:ORG_GRADLE_PROJECT_<key> = "<value>"`), and unset them (`Remove-Item Env:ORG_GRADLE_PROJECT_<key>`) before building production release APKs.

### K. Hybrid CMake-NDK + Gradle JNI Packaging (`outrun2-decomp`) & WSL Hygiene
- **External `build-android` -> `jniLibs` Flow**: In hybrid ports where Gradle packages prebuilt `jniLibs` (`android/app/src/main/jniLibs/arm64-v8a/libmain.so`) rather than running `externalNativeBuild`, bumping `versionCode`/`versionName` and running `.\gradlew.bat :app:assembleRelease` alone will package stale C++ binaries. Always:
  1. Verify `$env:JAVA_HOME` points to an installed JDK 17 (check `C:\Program Files\Microsoft\`, `Eclipse Adoptium`, or Android Studio `jbr` if the configured path is stale).
  2. Rebuild native code via `cmake --build build-android` using the NDK toolchain, then copy `build-android\libmain.so` into `android\app\src\main\jniLibs\arm64-v8a\libmain.so` before running `.\gradlew.bat :app:assembleRelease`.
- **Host/WSL Test Hygiene**:
  - Pass `OR2_EXE` pointing to the prepared `OR2006C2C.cache` when running decomp runtime tests (`test_native_runtime`, `test_frontend_vehicle_menu`) directly outside CTest.
  - When invoking Windows-checked-out `.sh` test scripts from WSL `bash`, strip CRLF line endings inline (`bash <(sed 's/\r$//' path/to/script.sh)`) and avoid PowerShell `$var` / `$(...)` interpolation inside double-quoted `wsl -e bash -lc "..."` commands.
- **Windows NDK, JDK & OutRun 2 Gotchas**:
  - Windows NDK compiler drivers are `.cmd` wrappers (e.g., `aarch64-linux-android28-clang++.cmd`), not `.exe`.
  - If `gradlew.bat` reports an invalid `JAVA_HOME`, resolve the installed `C:\Program Files\Microsoft\jdk-17*` folder explicitly before invoking Gradle.
  - Installed Android package ID is `org.outrun2.c2c` (not `com.outrun2decomp.app`).
  - `android/source/stb_vorbis.h` is a minimal forward header — check `android/source/stb_vorbis.c` for existing symbols (e.g., `stb_vorbis_get_comment`, `stb_vorbis_seek`) before declaring or calling them.
- **Android Fault-Log Visibility & Shared Latch Triage**: Always route `PcRaceUnmapped` / `std::exception` catch paths to the persistent file/logcat logger (`fault_log(...)`), not only `std::fprintf(stderr, ...)`. When multiple symptoms freeze simultaneously (traffic, missions, HUD counters, Retry/End), check for a shared `latched` flag (e.g., `t.latched` in `race_traffic_runtime.cpp`) before treating stuck UI as a purely cosmetic animation bug.

---

## 2. Release Version & AppStream Metadata Atomic Synchronization Law (Law 16)

In projects enforcing release metadata validation (e.g., `DKR-R`), version increments must be atomically registered in Linux AppStream metadata.

### The Mechanism
`scripts/validate_release_metadata.py` (tested by `runtime-recomp/tests/build_tooling_tests.py` -> `ReleaseMetadataTests`) asserts that the version string in `VERSION` exists inside `packaging/linux/dkr-port.appdata.xml` under `<releases><release version="X.Y.Z" date="YYYY-MM-DD">`.

### Failure Mode
Bumping `VERSION` without updating `dkr-port.appdata.xml` causes `validate_release_metadata.py` to exit with code 1. This fails both `Repository Safety` and `Lint and static analysis` CI workflows on push.

### Required Synchronization Routine
Whenever updating `VERSION`:
1. Edit `packaging/linux/dkr-port.appdata.xml` and insert the new release block at the top of `<releases>`:
   ```xml
   <release version="1.0.14" date="2026-11-01">
       <description>
           <p>Summary of handheld optimizations and fixes.</p>
       </description>
   </release>
   ```
2. Run local hermetic validation:
   ```powershell
   python scripts/validate_release_metadata.py
   python scripts/check.py --suite tooling
   ```
3. Commit both files atomically.

---

## 3. Upstream `pull_request_target` Fork CI Triage Invariant (Law 17)

### The Mechanism
Upstream repositories that execute CI workflows triggered by the `pull_request_target` event (such as `AurelioB/BanjoRecomp-Android`'s `validate-external` workflow) run in the context of the base branch with access to repository secrets.

By default, GitHub's `actions/checkout@v4` action refuses to check out fork PR code in `pull_request_target` workflows unless the base workflow file contains `allow-unsafe-pr-checkout: true`.

### Failure Signature
```text
Refusing to check out fork pull request code from a 'pull_request_target' workflow.
Checkout of fork PRs must be explicitly permitted with 'allow-unsafe-pr-checkout: true'
or initiated by authorized repository collaborators.
```

### Operational Rule
- This failure is an **upstream repository security posture**, not an error, defect, or merge conflict in the fork PR.
- **Do not** attempt workarounds, commits, or force-pushes in the fork branch to "fix" upstream checkout rejections.
- Rely exclusively on autonomous fork workflows (`Android APK` on `dmillerzx/*`) to validate builds and tests.
- Document upstream triage status and await manual maintainer review.

### ROM-Free Public Android CI Standard
- **Never Upload Copyrighted Assets for CI**: Static-recompilation ports build full release APKs locally; public GitHub Actions CI must validate open-source code without ROMs/discs:
  - For Gradle/NDK ports with a `probe` target (`BanjoRecomp-Android`), default `workflow_dispatch` inputs to `probe` / `Debug` so manual runs stay green without private ROMs.
  - For `.NET 10` Android (`RecompOne.Runtime`) CI on `ubuntu-latest`, run `sudo env "PATH=$PATH" dotnet workload install android` with `working-directory: /tmp` to avoid both `/usr/share/dotnet` permission errors and multi-`.csproj` MSBuild ambiguity.
  - On newly forked repos, remind the user to enable workflows once on the GitHub **Actions** tab so `push` triggers run automatically.

---

## 4. Vulkan Mobile Scissor Rect & Viewport Clamping Invariant (`VUID-00282`)

On Qualcomm Adreno 650 (and all mobile Tile-Based Deferred Rendering GPUs):
- Negative scissor offsets (`left < 0` or `top < 0`) violate Vulkan specification `VUID-VkRect2D-offset-00282` and cause mobile hardware drivers to discard draw calls entirely.
- When rendering 2D HUDs, 3D viewports, or widescreen letterboxes, all scissor coordinates must be clamped strictly against target framebuffer boundaries (`[0, fbWidth]`, `[0, fbHeight]`) before calling `vkCmdSetScissor`.
- Zero-area or inverted rects must fall back to `VkRect2D{ {0, 0}, {0, 0} }`.

---

## 5. Platform-Agnostic Git Patch Streaming in Tests

When invoking `git apply` inside Python contract or unit tests across multiple host platforms:
- Never pass absolute Windows filesystem paths (`C:\...`) to `git apply <path>`, as MSYS/MinGW git misinterprets Windows drive prefixes.
- Always stream patch bytes via standard input:
  ```python
  subprocess.run(
      ["git", "-C", stage, "apply", "--recount", "--whitespace=error", "--ignore-space-change", "-"],
      input=patch_path.read_bytes(),
      check=True,
  )
  ```

---

## 6. Downstream Port README & Attribution Standard

Every downstream Android/handheld port repository (`dmillerzx/*`) must maintain a unique, self-contained `README.md` rather than leaving an unedited upstream template:

1. **Uniform Badge Bar, Callouts & Fork Identity**:
   - Standardize on the 7-badge header (`Latest Android APK`, `Platform`, `Graphics`, `Obtainium Ready`, `GitHub Issues`, `Total Downloads`, and `Android CI` pointing to a live Android workflow), followed by `> [!NOTE] Native Android-Only Fork` and `> [!TIP] Save Data & Checksum Verification` (with `/sdcard/Android/data/<pkg>/files/` and `.sha256` verification command).
   - Reflect baked-in mods in the project name/title (e.g., `Ultimate` when a ROM hack is statically recompiled into the APK).
   - Lead with a *"What Makes This Android Fork Different"* comparison table documenting every downstream change, including custom QOL additions, crash/overlay fixes, widescreen, 60 FPS pacing, and adaptive icon support.
   - **Trim Upstream Desktop Prose**: Never leave a full upstream desktop README appended below the Android sections. Summarize only key gameplay features and link to `README.original.md`, `docs/README.md`, or the upstream repo for desktop instructions.
2. **Primary User Input Clarity**:
   - When gameplay/rendering enhancements live purely in native port patches over retail data, explicitly document that **vanilla retail ROM/disc dumps** are the primary supported input.
   - When a ROM hack's modified overlays and CD/LBA layouts are statically recompiled into the APK (e.g., **SOTN Ultimate v1.5**), explicitly document the exact required **pre-patched** ROM/disc version (unless a runtime binary patcher is bundled) so users do not supply incompatible vanilla discs.
3. **Visuals, UTF-8 Hygiene & Quick Start**:
   - Include `docs/assets/icon.png` and real RP5 gameplay screenshots, Android Quick Start instructions, and Snapdragon 865 / Adreno 650 hardware compatibility notes.
   - When editing `README.md` via Windows PowerShell or `gh api`, enforce UTF-8 encoding and check for `U+FFFD` replacement characters before pushing.
4. **Dedicated `## Credits` Section**:
   - Always include and preserve a dedicated `## Credits` section linking the ROM hack project, upstream recompilation/runtime authors, decompilation contributors, and original game creators.

---

## 7. Side-by-Side Clean-Install User Onboarding QA Standard

Never sign off an Android port release based solely on a pre-configured daily-driver installation where ROMs, caches, or `appops` grants already exist:
1. Build a side-by-side test APK using a `.test` `applicationIdSuffix` (leaving daily-driver packages and `/storage/<SD_ID>/ROMs/` untouched) with a runtime isolation toggle (e.g. `<ExternalFilesDir>/.isolated_test`).
2. Uninstall any prior `.test` package cleanly (`adb uninstall`) and drive cold launches via UI automation (`scripts/android_ui.py`) through all 4 real-user onboarding states:
   - Ungranted `MANAGE_EXTERNAL_STORAGE` state.
   - Empty data directory (no game files copied yet).
   - Wrong/invalid ROM or EXE edition.
   - Full UI/SAF **Choose Folder** selection into live gameplay boot and controller input.
3. Verify `<ExternalFilesDir>/<app>.log` records complete diagnostics cleanly, then uninstall `.test` packages and remove isolation markers before shipping.

---

## 8. Local NDK Stripping & JDK Preflight

- When Gradle's `stripReleaseDebugSymbols` skips stripping large native `.so` binaries (shipping >200 MB of DWARF debug sections), strip explicitly with NDK `llvm-strip.exe` before `assembleRelease` and verify entry symbols (e.g. `SDL_main`) remain exported via `llvm-nm -D`.
- If the shell's inherited `JAVA_HOME` points to a stale JDK path, set `$env:JAVA_HOME` explicitly to the installed JDK 17 directory before invoking `gradlew.bat`.

---

## 9. .NET Android Clean Publish & Mandatory Pre-Release Smoke Test

1. **Clean `obj/` and `bin/` Before Every Release `dotnet publish`**:
   - On `net10.0-android` projects (e.g., `RecompOne.SoTN.Android.csproj`), incremental `dotnet publish -c Release` builds can leave `classes.dex` and `libxamarin-app.so` / marshal-method tables out of sync, causing an immediate startup `java.lang.UnsatisfiedLinkError` on `MainActivity.n_onCreate`.
   - Always delete `obj` and `bin` (`Remove-Item -Recurse -Force obj, bin`) before running `dotnet publish -c Release` for any release APK.

2. **Mandatory Pre-Release Hardware Smoke Test**:
   - Never tag, push, or publish a GitHub release APK without first installing the **exact release APK** onto the connected RP5 (`adb -s <serial> install -r <apk>`) and verifying:
     1. Cold launch (`monkey -p <pkg> -c android.intent.category.LAUNCHER 1`) stays alive after 3-4 seconds (`pidof <pkg>` non-empty and `dumpsys window | grep mCurrentFocus` shows `MainActivity`).
     2. `adb -s <serial> logcat -d` has zero `AndroidRuntime` / `FATAL` / `UnsatisfiedLinkError` entries for `<pkg>`.
     3. The app's external log (`sotn.log`, `outrun2006.log`) confirms graphics context, audio initialization, and initial overlay/asset loading succeeded.
   - Force-stop the app and return the RP5 OLED display to `mWakefulness=Dozing` before publishing.

3. **Pre-PR Verification & Public Author Hygiene**:
   - Never open or push an upstream PR until end-to-end RP5 verification confirms clean boot into gameplay, target FPS/audio, and zero visual regressions.
   - Before pushing to any public remote, verify `git log -1` uses `dmillerzx <15316948+dmillerzx@users.noreply.github.com>` (never a private email).

---

## 10. Public Repo Launch, Funding & Discovery Checklist

When publishing a new public `dmillerzx` port or handheld tool repository:

1. **`.github/FUNDING.yml`**: Include all three support avenues:
   ```yaml
   github: dmillerzx
   ko_fi: dmillerzx
   buy_me_a_coffee: dmillerzx
   ```
2. **README Cross-Links & Support Footer**: Include a short `## More Android Ports` link to `github.com/dmillerzx` + `Obtainium-Emulation-Pack`, plus a non-aggressive `## Support` footer linking GitHub Sponsors, Ko-fi, and Buy Me a Coffee (run through `.agents/skills/ghost/SKILL.md`).
3. **GitHub Metadata & Fork Features**: Set discovery topics (`gh repo edit --add-topic ...`), homepage URL (`https://github.com/dmillerzx/<repo>/releases/latest` for APK ports), and enable Issues/Discussions on forks (`gh repo edit <owner>/<repo> --enable-issues --enable-discussions`, since GitHub disables both on new forks by default).
4. **Profile & UI Verification**:
   - Add the port to the table in `dmillerzx/dmillerzx` `README.md`.
   - Remind the user to enable **Settings → Features → Sponsorships** and upload a 1280×640 **Social preview** banner (`usesCustomOpenGraphImage: true` via GraphQL).

