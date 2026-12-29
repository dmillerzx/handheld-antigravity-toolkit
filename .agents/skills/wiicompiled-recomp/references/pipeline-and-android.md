# WiiCompiled Translation, Pulsar Mods & Android ARM64 Cross-Compile Reference

## 1. Zero-Dependency Retail Disc Extraction (Windows Host)
- **Archive Extraction (`.7z`):** `7z.exe` is not preinstalled; use Windows 11's built-in `tar -tf` / `tar -xf` (`bsdtar`) to extract `.wbfs`/`.iso` into `C:\Builds\<spike_dir>\disc\` (keep heavy spike/NDK builds under Defender-excluded `C:\Builds\`, not `%TEMP%\`, to avoid `MsMpEng` scan overhead).
- **AES-128-CBC Wii Partition Decryption (No `pip` Deps):** Neither `cryptography` nor `pycryptodome` is installed in the host Python 3.12 env. Decrypt Wii data partitions (`main.dol`, `rel/StaticR.rel`, FST, `Binaries/Code.pul`) via Python stdlib `ctypes` calling Windows `bcrypt.dll` (`BCryptOpenAlgorithmProvider("AES")`, `BCRYPT_CHAIN_MODE_CBC`, `BCryptDecrypt`). Delete extracted `.wbfs` immediately after binary extraction.
- **Clean `RMCE01` Reference Digests (`projects/mkwii-ntsc-u/recomp.yml`):**
  - `main.dol` (`2,749,248` B): `d2beec1b1645fcd134efe9e7e63774b546667764ed8d431029daccd725995694`
  - `rel/StaticR.rel` (`4,902,804` B): `1168107f8fdef27a356df76036db55afe4fbf7752606dbac991726701133a617`

## 2. Exact `Translator.Cli` Command Chain
Set `$env:MKW_TRANSLATOR_ELF = "1"` on Windows hosts before step 2 so generated `.S` data blobs emit ELF `.rodata` cleanly:

1. **Build CLI:**
   ```powershell
   dotnet build translator/src/Translator.Cli/Translator.Cli.csproj -c Release -p:NuGetAudit=false
   ```
2. **Base Recursive Lift (MUST emit `--output-metadata`):**
   ```powershell
   dotnet run --no-build -c Release --project translator/src/Translator.Cli -- `
     translate-recursive 0x800060A4 --project projects/mkwii-ntsc-u/recomp.yml `
     --output-metadata generated/base_translation_output.json
   ```
3. **Base Manifest (MUST pass `--translation-output-metadata` on unpatched CLIs so `InteriorToOtherTranslation` is honored):**
   ```powershell
   dotnet run --no-build -c Release --project translator/src/Translator.Cli -- `
     emit-base-manifest --project projects/mkwii-ntsc-u/recomp.yml `
     --translation-output-metadata generated/base_translation_output.json
   ```
4. **Mod Translation (MUST pass both `--base-manifest` & `--base-translation-output-metadata`; add `--skip-retro-wfc` for non-WFC mods like MKWDX):**
   ```powershell
   dotnet run --no-build -c Release --project translator/src/Translator.Cli -- `
     translate-mod --project projects/mkwii-ntsc-u/recomp.yml --profile mkwdx `
     --base-manifest build/base/mkwii_base_manifest.json `
     --base-translation-output-metadata generated/base_translation_output.json `
     --skip-retro-wfc --emit-cpp
   ```
5. **Data Init & Build Shards (MUST pass `--resolved-profile` & `--retro-cpp-dir` or mod functions drop to `0`):**
   ```powershell
   dotnet run --no-build -c Release --project translator/src/Translator.Cli -- `
     generate-data-init --project projects/mkwii-ntsc-u/recomp.yml
   dotnet run --no-build -c Release --project translator/src/Translator.Cli -- `
     emit-build-shards --project projects/mkwii-ntsc-u/recomp.yml --profile mkwdx `
     --resolved-profile generated/mkwdx/resolved_dispatch_profile.json `
     --retro-cpp-dir generated/mkwdx/cpp
   ```

## 3. Known Kamek/Pulsar & Cross-Compilation Gotchas
- **Overlapping Kamek/Pulsar Patch Order (`OverlayFunctionBuilder.cs:144` & `ModDataPatchWriter.cs:127`):** Kamek/Pulsar `.bin`/`Code.pul` patch streams are **ordered programs** (last write wins), not unordered maps. Both sites must iterate patches in exact input command-stream order—never sort (`.OrderBy(CommandAddress)`) or deduplicate before applying sequential overrides, or `Write16` (`+2`) is inverted after `Write32` (`+0`), corrupting `mr r0, r3` (`0x7C601B78`) into invalid opcode `0x7C607530` (`UNIMPLEMENTED xo_664`).
- **Windows Host -> Android NDK ELF `.S` Section Directive (`AssemblyBlobWriter.cs:30`):** Emit assembly section directives keyed off **target format** (`#if defined(__ELF__)` -> `.section .rodata,"a",@progbits`, `#elif defined(__APPLE__)` -> `.section __TEXT,__const`, `#else` -> `.section .rdata,"dr"`), never host OS. Running unpatched `Translator.Cli` on Windows emits COFF `.section .rdata,"dr"`, which fails Android NDK Clang (`aarch64-none-linux-android30`) with `error: unknown flag`.
- **Split-Switch `bctr` Overlays (`emit-base-manifest`):** If `emit-base-manifest` runs without `base_translation_output.json`, `BaseManifestBuilder` ignores `InteriorToOtherTranslation = true`, letting `MAP.txt` switch labels (`Section::CreateSectionPages_switch`, etc.) split enclosing functions and mis-home Kamek patches onto dead 12-byte stubs (causing null-page `InvokeIndirectJump` crashes such as Start-button pause in Battle/VS). Before compiling, assert zero mis-homed `rr_overlay_*` stubs on `bctr` switch entries (e.g., verify `rr_overlay_805FB4F0` is present, not `rr_overlay_805FB524`).
- **NTSC-U `MAP.txt` Completeness (`RelProlog` / `.ctors`):** Do not generate an NTSC-U `MAP.txt` solely by offset-shifting PAL `MAP.txt` via `guest_versions.inc` — that drops ~164 NTSC-U-only entries (including `StaticR.rel` `.ctors` such as `0x805B69B4`), causing an immediate `RelProlog` `not translated` crash on boot. Source exact NTSC-U function entries (or extract `func_*` addresses from a verified NTSC-U `libGameCombined.so` and overlay named symbols).

## 4. Android ARM64 NDK Verification Checklist
- **Flags:** `-DCMAKE_TOOLCHAIN_FILE=$ndk/build/cmake/android.toolchain.cmake -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-30`, `-O2 -mcpu=cortex-a77 -Wl,-z,max-page-size=16384`.
- **Post-Link Audit:**
  1. Strip with `llvm-strip --strip-unneeded` (MKWDX 10.5 + `RMCE01` baseline: `95.37 MB` stripped vs `870.82 MB` unstripped `-g`).
  2. Verify 16 KB alignment: `llvm-readelf -l <lib.so> | Select-String "LOAD"` -> every `LOAD` segment `0x4000`.
  3. Verify zero missing translated/mod symbols: `llvm-nm -u --demangle <lib.so> | Select-String "func_|rr_overlay|rr_mod|sub_8|kData_|kModuleImage"` -> count `0` (only `GX_HLE_*`, `PPC_*`, `MemoryInline::*`, `TranslatedFunctionRegistry::*`, `RecompMod::*` runtime hooks + libc/libm should remain undefined).
- **Windows Combined Link (`build.ninja`):** Ninja deletes `@CMakeFiles\RetroRewind.rsp` right after linking; when linking `libGameCombined.so` separately, parse `build.ninja` directly for object inputs/`LINK_LIBRARIES` and pass `-soname=libGameCombined.so` (not `-Xlinker -Wl,-soname,...`).
- **DriftDroid RP5 Launch & Evdev Mapping:** When `applicationId` differs from `namespace` (`com.driftdroid.android.mkwdxtest`), launch with the full Java class: `am start -n com.driftdroid.android.mkwdxtest/com.driftdroid.android.MainActivity --es product retro_rewind`. On RP5 `/dev/input/event8`, Wii buttons map to `BTN_EAST` (`305`) = A, `BTN_SOUTH` (`304`) = B, `BTN_START` (`315`) = Start/Pause, and `ABS_HAT0Y` (`17`) / `ABS_HAT0X` (`16`) = D-Pad.
