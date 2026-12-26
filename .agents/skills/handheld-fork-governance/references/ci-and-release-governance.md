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
- **Pre-Upload `.sha256` Parity Check**: Before running `gh release create`, recompute the APK's SHA-256 (e.g., via Python `hashlib.sha256` when `Get-FileHash` is unavailable in PowerShell) and compare against `<apk>.sha256`. Always regenerate the `.sha256` file if the APK was rebuilt after the prior release so a stale hash is never uploaded.
- **Zero-Wake RP5 Obtainium Live Sync**: Updating `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/<pkg>.json` and `/sdcard/Download/rp5_master_obtainium.json` via `adb` does not require waking the RP5 OLED (run while `mWakefulness=Dozing`). Populate live `app_data` `apkUrls` with `assets[].url` (`https://api.github.com/repos/.../releases/assets/<id>`), `apkSizeBytes`, microsecond `releaseDate`, and `consecutiveFailedChecks: 0` from `gh api repos/<owner>/<repo>/releases/tags/<tag>` (keeping `browser_download_url` in `configs/rp5_master_obtainium.json`).
- **Post-Tag Merged PR Attribution**: Before finalizing release communication or closing out an audit, compare `gh pr list --state merged` timestamps against the latest release tag timestamp (`gh release view <tag> --json publishedAt`). If a community PR merged *after* the latest release was tagged, do **not** retroactively add it to the already-shipped release notes (the binary does not contain it). Instead:
  1. Add an `## [Unreleased]` entry at the top of `CHANGELOG.md` linking the PR and crediting `@author`.
  2. Post a short PR comment confirming it merged after `<last-tag>`, is live on `<branch>`, and will ship with full credit in `<next-tag>`.
- **Obtainium Pack Dual Sync (Repo + Latest Release):** `dmillerzx/Obtainium-Emulation-Pack`'s Quick Start links `releases/latest/download/obtainium-emulation-pack-latest.json`. Committing to `main` alone leaves the download URL stale — always tag and publish a matching `--latest` GitHub Release uploading `obtainium-emulation-pack-latest.json` and `.sha256` whenever syncing the pack.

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
- Note that `gh release view --json` has **no** `isLatest` field — verify the `Latest` badge via `gh release list -R <owner>/<repo> -L 3`, and use `gh release view <tag> --json tagName,name,publishedAt,url,assets` to read asset IDs (`assets[].apiUrl`), sizes, and timestamps for Obtainium `app_data`.

### I. Windows `Package-Android-Preview.ps1` Invocation
- Always set `$env:JAVA_HOME` to a valid installed JDK 17 directory before invoking `Package-Android-Preview.ps1`.
- Always pass **absolute paths** for `-BuildDirectory`, `-SdlSource`, `-StageDirectory`, `-Gradle`, and `-OutputDirectory`; passing a relative `-SdlSource` causes Gradle (`packaging/android`) to fail resolving `org.libsdl.app`.
- After merging upstream commits into `DKR-R`, run `python DKR-R/scripts/apply_dependency_patches.py --require-all --repair` before `cmake --build DKR-R/build/android-arm64 --target DKRPortGame --parallel` so `extern/n64-modern-runtime` and `extern/rt64` patches stay applied.
- Always pass `-VersionCode` strictly greater than the previously shipped floor (`>= 1080027` for `DKR-R`) to prevent `INSTALL_FAILED_VERSION_DOWNGRADE` on existing RP5 installs.
- Verify the packaged APK actually contains all expected `lib/arm64-v8a/*.so` libraries (e.g., via Python `zipfile`) before installing/publishing; relative `-StageDirectory` paths cause Gradle's `jniLibs.srcDirs` to silently omit `.so` files.
- For `.NET` Android ports (`SymphonyRecomp-Ultimate-Android`), run `dotnet clean -c Release` (or delete `obj/` and `bin/`) before `dotnet publish RecompOne.SoTN.Android.csproj -c Release -p:AndroidPackageFormat=apk` **without `-r android-arm64`**—incremental publishes or `-r` on multi-RID projects can desync marshal tables or strip `MainActivity.n_onCreate` from `libxamarin-app.so`.
- Use `--target DKRPortGame libDKR-R-ModWorker.so libSDL2.so` on `DKR-R` to skip desktop-only host tests (e.g., `DKRPresentationPolicyTests` static asserts that fail under Android's `Modern` default).
- In `DKR-R` v1.0.22+, staged RT64 patches `0010`-`0021` / `0018`-`0019` remain desktop-only (`if(NOT ANDROID)`), while `0007`-`0009` stay enabled on Android via `0009-batch-menu-texture-preloads-android.patch` (9-arg `GeneratedMips::uploadRGBA32`).
- Quote CMake version defines in Windows PowerShell 5.1 (e.g., `"-DDKR_RELEASE_VERSION=1.0.22"`) so PowerShell does not split on `.`.
- Local Gradle 8.13 is available at `C:\Android\gradle-8.13\bin\gradle.bat`. If `Get-FileHash` is unavailable in the PowerShell session (causing `Package-Android-Preview.ps1` to throw at its final line after `BUILD SUCCESSFUL`), compute the `.sha256` file with `certutil -hashfile <apk> SHA256`.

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
- **Stalled `ninja` vs. Shader-Gen Buffering Guardrail**: In `outrun2-decomp`, step `[1/283]` (`Generating generated/pc_vk_shaders.hpp`) invokes `python` (`compile_vulkan_shaders.py`) to sequentially compile **1,076** `prepared_*.spv` shaders (~30 min on Windows) while `ninja` buffers stdout — so `ninja` legitimately sits at ~`0.03s` CPU with no `.ninja_log` and no `clang++` children. Before terminating `ninja` or wiping `build-android`:
  1. Check `Get-Process python` and watch whether `<build>/generated/prepared_*.spv` count/timestamps are advancing (~1–2/sec). If advancing, let it finish.
  2. Only if **neither** `clang++` nor `python` is active/advancing, remove stale `.ninja_lock`/corrupt `.ninja_log`/`.ninja_deps` and allow one bounded retry (or switch to a clean build dir per `no-retry-loops.md`).
  3. Before copying a cached `pc_vk_shaders.hpp` to skip regeneration, verify no dependency (e.g., `tools/compile_vulkan_shaders.py`, `src/render/vulkan/vk_context.hpp`) is newer than the cached header.
- **Multi-Build-Dir Active Cache Selection**: When multiple CMake build directories exist (e.g., `build-android` vs. `build-android-clean`), always compare `LastWriteTime` of `libmain.so` and `generated/pc_vk_shaders.hpp` across `build-android*` first and target the newest active cache instead of assuming `build-android` is current.

### L. `src_ssx3` (`SSX3RecompAndroid`) Git-Bash `android/build_apk.sh` Packaging
- Running `bash android/build_apk.sh` with defaults on this Windows workstation requires five explicit parameters:
  1. **16 KB-Aligned `SDL2 2.30.9`:** `src_ssx3/build-android/apk/lib/arm64-v8a/libSDL2.so` is 4 KB-aligned (`0x1000`, rejected by `build_apk.sh`'s `llvm-readelf` check), and `SDLActivity.java` strictly enforces `2.30.9` (so `DKR-R`'s `2.32.10` triggers a C/Java version mismatch dialog). Always use the permanently installed 16 KB-aligned `SDL2 2.30.9` at `C:/Android/sdl-prefix-16k/lib/libSDL2.so` (built with `-Wl,-z,max-page-size=16384`).
  2. **Toolchain & NDK Env:** Explicitly export `BT=C:/Android/Sdk/build-tools/35.0.0`, `PLATFORM=C:/Android/Sdk/platforms/android-35/android.jar`, `D8_JAR=C:/Android/Sdk/build-tools/35.0.0/lib/d8.jar`, `STRIP`/`READELF` from `C:/Android/Sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/windows-x86_64/bin/`, `JDK8` (Adoptium JDK 11), `JAVA_HOME` (Microsoft JDK 17), and `HOOK_DIR=build-android/adrenotools/src/hook`.
  3. **Release Naming & `VERSION_CODE` Band:** Pass `RELEASE=1`, `VERSION_NAME=<X.Y.Z>`, `APK_NAME=ssx3-android-<X.Y.Z>.apk` (matching Obtainium's `ssx3-android-.*\.apk$` regex), and `VERSION_CODE=$(date +%y%m%d)00` (e.g., `26122500`) strictly above both RP5's installed code and upstream's `26122100` band.
  4. **Stale-Native Check:** Only set `ALLOW_STALE_NATIVE=1` after confirming via `git log -1` that every file with an mtime newer than `build-android/libmain.so` was last committed *before* `libmain.so` was built.
  5. **Invocation:** Invoke via an LF-only scratch `.sh` file (`& "C:\Program Files\Git\bin\bash.exe" <path>`), never multiline PowerShell `bash -c`.

### M. Clean Upstream PR Branching & Audit Hygiene (`downstream -> upstream`)
- **Audit Against `upstream`, Not Just `origin`**: `git status -sb` only checks `origin`. Always run `git fetch upstream` and `git rev-list --left-right --count HEAD...upstream/<branch>` plus `gh pr list --repo <upstream> --author dmillerzx --state all` to see true upstream lag and existing open PRs. If a sync or PR is deferred for safety/churn (e.g., `DKR-R` `v1.0.22`), record it under `Next` in `handoffs/rp5-ports.md`.
- **Clean Branch**: Create a dedicated branch from `upstream/<branch>` (e.g., `upstream-pr-<topic>`), apply only upstream-relevant fixes, and strip fork-only `#ifdef __ANDROID__` debug logging, version bumps (`build.gradle`, `VERSION`), and downstream README/badge edits.
- **Temp-Worktree Cherry-Pick & Fork-Issue Scrubbing:** When appending a downstream fix onto an open upstream PR branch, apply it via `git worktree add <tmp_wt> <pr_branch>` + `git cherry-pick --no-commit <sha>` (leaving untracked Android build artifacts in the main checkout untouched), verify referenced symbols exist on the PR base (`git grep`), and **strip downstream fork issue references (`#N`) from the reworded commit message** so GitHub does not auto-link unrelated issues on the upstream repository.
- **Verify & Submit**: Inspect `git diff upstream/<branch>` to confirm zero Android/debug noise remains, push the branch to `origin`, switch the local checkout back to the downstream branch, and open the PR with `gh pr create --body-file <file>` (per PowerShell CLI rules).
- **Fork Ownership & Remote Preflight Before Release/Install:** Before downloading/installing a release APK or attempting `git push`/`gh release create`, verify ownership via `gh repo view <owner>/<repo> --json nameWithOwner,isFork,parent` and inspect `git remote -v` + `gh repo list dmillerzx`. State explicitly whether a build comes from `dmillerzx/*` or upstream (e.g., `dmillerzx/BanjoRecomp-Android` `v0.1.9` vs. `AurelioB` `v0.1.1`), and commit/tag locally without pushing when a repo has no remote or points only to a third-party upstream (e.g., `phobos665/DirectXbox-Recomp`). Always verify the active branch and downstream remote name via `git status -sb` + `git remote -v` rather than assuming `origin/main` (e.g., `src_symphony_recomp` pushes to `downstream/android-port-ultimate`, while `origin` is upstream `sergiomanzur/SymphonyRecomp`).
- **Stale Submodule `index.lock` Recovery:** If committing inside a submodule fails with `.git/modules/.../index.lock: File exists`, verify no `git` process is active (`Get-Process git -ErrorAction SilentlyContinue`) before removing the stale lock and retrying.
- **PowerShell 5.1 `gh --jq` & Tag-Clobber Resilience**:
  - In Windows PowerShell 5.1, complex `gh ... --jq` expressions containing escaped `\n`, pipes, or nested quotes frequently split arguments (`accepts 1 arg(s), received 2`). Prefer piping `gh api ... | ConvertFrom-Json` directly in PowerShell (or `gh ... --json ... | Out-File -Encoding utf8` / `python` when bare `gh issue view` emits empty stdout).
  - If `git fetch --all --tags <remote>` aborts with `[rejected] <tag> (would clobber existing tag)`, do not retry `--tags`. Inspect upstream directly via `git fetch --force <remote>` (without `--tags`), `gh api repos/<owner>/<repo>/compare/<base>...<branch>`, and `gh release view <tag> -R <owner>/<repo>` to check whether commits are already merged.
- **Submodule Fork Replay (`git commit-tree`) & Dedicated Release Branches**: When a submodule fork hosts release branches alongside a different upstream `main` (e.g., `dmillerzx/xboxrecomp` `rp5-v0.1.x` vs. `main`) or local cherry-picks carry a private committer email and dirty nested `third_party/*` submodules:
  1. Replay commits onto the noreply base branch with `git commit-tree` (leaving working-tree submodules untouched), setting `GIT_COMMITTER_EMAIL=15316948+dmillerzx@users.noreply.github.com` while preserving original upstream authors and trees.
  2. Assert exact base and tip `^{tree}` parity (quote `'REF^{tree}'` in PowerShell 5.1 so `{tree}` is not parsed as a ScriptBlock) and verify zero private emails remain in `git log`.
  3. Push only to the dedicated release branch (never `main`), then update the parent repository's submodule gitlink to the pushed noreply SHA so `git clone --recursive` resolves cleanly.
- **Submodule `.gitmodules` vs. Local `origin` Check:** A parent repo's `.gitmodules` can point to your fork (`https://github.com/dmillerzx/<repo>.git`) while the initialized submodule's local `origin` still points to upstream (`phobos665/...`). Always inspect both `.gitmodules` and `git -C <submodule> remote -v` before pushing a submodule release branch, and push explicitly to the fork URL (`git -C <submodule> push https://github.com/dmillerzx/<repo>.git <branch>:refs/heads/<branch>`) rather than assuming `origin`.
- **Explicit Public Author Override:** Local port checkouts, tooling/pack repos (`Obtainium-Emulation-Pack`, `handheld-antigravity-toolkit`), and fresh temporary clones (e.g., `dmillerzx/dmillerzx`) may inherit a private or placeholder (`antigravity@local`) email and trigger GitHub `GH007` rejection. Always pass `-c user.name=dmillerzx -c user.email=15316948+dmillerzx@users.noreply.github.com` (or set local `user.name`/`user.email`) on every public commit and annotated tag, and verify `git log -1 --format="%h %an <%ae> %s"` before pushing.
- **Detached-Worktree `--force-with-lease`:** When rebasing an upstream PR branch in a temporary detached `git worktree` (so the main checkout stays untouched), bare `--force-with-lease=<branch>` fails with `(stale info)` because there is no local tracking ref. Pass the explicit expected remote OID: `--force-with-lease=refs/heads/<branch>:<old_sha>`.
- **Upstream-Shadowed Local Tags:** In forks that fetch `upstream`, a release tag (e.g., `android-v0.2.9`) can exist locally pointing at an upstream commit while absent on `origin`. Check `git ls-remote --tags origin <tag>` before aborting; if absent on `origin`, re-point locally with `git tag -f -a <tag>` onto the downstream commit and push to `origin`.

### N. `Banjo-Kazooie-Recomp` WSL Gradle 9.5.1 Packaging & Submodule Patch Guard
- **WSL Gradle 9.5.1 Required:** `Banjo-Kazooie-Recomp/android` ships no `./gradlew` wrapper and AGP rejects Gradle 8.13 (`Minimum supported Gradle version is 9.1.0`). Build inside WSL with `/root/.local/gradle-9.5.1/bin/gradle :app:assembleRelease --no-daemon`, exporting `ANDROID_HOME=/root/Android/Sdk`, `ANDROID_NDK_HOME=/root/Android/Sdk/ndk/28.2.13676358`, `BANJO_ANDROID_SDL2_PREFIX=/root/Android/prefixes/SDL2-2.32.10-android-arm64`, `BANJO_ANDROID_FREETYPE_PREFIX=/root/Android/prefixes/freetype-2.13.3-android-arm64`, `BANJO_ANDROID_VERSION_NAME=<ver>`, and `BANJO_ANDROID_VERSION_CODE=<code>`.
- **Signing Keystore Parity:** Downstream Banjo APKs are signed with **WSL** `/root/.android/debug.keystore` (`androiddebugkey` / `android`, cert SHA-256 `f3e5d215...`) — **not** Windows `%USERPROFILE%\.android\debug.keystore` (`d42738bb...`). Verify signer parity with `apksigner verify --print-certs` before installing or shipping.
- **Preserve Intentional Dirty Submodules:** `Banjo-Kazooie-Recomp` carries intentional uncommitted local patches inside third-party submodules (`lib/RecompFrontend` `ui_state.cpp`/`ui_config_tab_graphics.cpp`/`input_state.cpp`, `lib/rt64/src/contrib/plume/plume_vulkan.cpp`, `lib/bk-decomp/tools/n64splat`). Always inspect `git diff` inside submodules rather than blindly running `git submodule update --force`, and commit only parent-repo tracked files (`android/app/...`).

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

## 8. Local NDK Stripping, `CMakeCache.txt` Lookup & APK `.so` Verification

- When Gradle's `stripReleaseDebugSymbols` / `stripDebugDebugSymbols` skips stripping large native `.so` binaries (shipping >200 MB of DWARF debug sections), read `CMAKE_STRIP:FILEPATH=` directly from `<build_dir>/CMakeCache.txt` instead of guessing `$env:LOCALAPPDATA\Android\Sdk\ndk` (on this workstation the Android SDK/NDK lives at `C:\Android\Sdk`). Strip explicitly with `& $strip --strip-unneeded <dst>.so` before Gradle packaging and verify required entry symbols (e.g. `SDL_main`) remain exported via `llvm-nm -D`.
- If the shell's inherited `JAVA_HOME` points to a stale JDK path, resolve an installed JDK 17 directory (`C:\Program Files\Microsoft\jdk-17*`, `Eclipse Adoptium`, or Android Studio `jbr`) and set `$env:JAVA_HOME`, `$env:ANDROID_HOME`, and `$env:ANDROID_SDK_ROOT` (`C:\Android\Sdk`) before invoking `gradlew.bat`.
- When verifying packaged APKs with `useLegacyPackaging = true`, inspect `lib/arm64-v8a/*.so` entries via Python `zipfile` and check uncompressed `file_size` rather than total APK size alone (deflate compression shrinks a ~53 MB stripped `libmain.so` to ~13 MB inside a ~15 MB APK once manifest/packaging tasks re-run cleanly).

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

---

## 11. Port Repo Badge Standard, Branch-Pinned CI, Pre-Release Sync & BYOD CI

1. **Canonical Badge Bar & Branch-Pinned CI**:
   - Standardize Android port `README.md` headers on the centered `for-the-badge` set (`Latest Android APK`, `Platform`, `Graphics`, `Obtainium Ready`, `Verified RP5`, `License`, `BYOD Required`, `Sponsor @dmillerzx`, `Listed on DroidPorts`/`PlayPorted` using `for-the-badge` shields, `GitHub Issues`, `Total Downloads`, `Android CI`) plus `## More Android Ports` and `## Support` footers and full GitHub repository topics (up to 20).
   - Always include `?branch=<default_branch>` on `shields.io/github/actions/workflow/status/...` URLs (e.g., `?branch=main` or `?branch=android`) so failed tag-push runs never turn a green default-branch badge red.

2. **Pre-Release-Only / Early-Alpha Repo Checklist**:
   - When all releases on a public repo are pre-releases (e.g., early-alpha shell APKs), update all 4 layers atomically:
     1. Pass `--prerelease --latest=false` to `gh release edit` (omitting `--latest=false` leaves a previously pinned `Latest` release marked `Latest`).
     2. Add `&include_prereleases` to `shields.io/github/v/release/...` badges (in the repo README and `dmillerzx/dmillerzx` profile README) and link to `/releases` instead of `/releases/latest` (which 404s with no full release).
     3. Set `"includePrereleases": true` in `configs/rp5_master_obtainium.json`, `projects/Obtainium-Emulation-Pack/obtainium-emulation-pack-latest.json` (plus `.sha256` and `gh release upload --clobber` if tracked), and RP5 live `/sdcard/Android/data/dev.imranr.obtainium/files/app_data/<pkg>.json`.
     4. Place a top `> [!CAUTION]` alpha warning in `README.md` and release notes, and mark the title `HOLD` in `handoffs/droidports_updates.md`.

3. **Lightweight CI for BYOD Static-Recomp Repos**:
   - Even when lifted game libraries cannot be compiled in public GitHub Actions, ship `.github/workflows/android-ci.yml` verifying invariants (`verify_android_invariants.py`, `check_log_tags.py`), Python/JSON/BYOD hygiene, self-tests, and `aapt2` + `javac` Android launcher compilation.
   - If icon/asset PNGs are tracked via Git LFS (`*.png filter=lfs`), pass `lfs: true` to `actions/checkout@v4`, select stable numeric SDK platforms (`android-[0-9][0-9]/android.jar` to avoid beta jars), and compile with `javac -source 8 -target 8 -classpath "$PLATFORM"` (never `--release 8` against `android.jar`).

4. **Community Fork Audit (`>1 MB` Blob Handling)**:
   - GitHub's `contents/` API omits `content` for files over 1 MB. Fetch large uploaded patches/archives via `download_url` (or `git/blobs/<sha>`) and diff against both the fork merge-base and current `main` before deciding whether any commits are unmerged.

