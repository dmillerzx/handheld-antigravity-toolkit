# Cartridge, Disc Packaging & External Drive Hygiene

## 1. ROM Packaging & Compression Standards

Handheld frontends (ES-DE) and emulators (RetroArch cores, Mupen64Plus FZ, Dolphin, DuckStation, NetherSX2) require clean archive structures without nested subdirectories.

### A. Nintendo 64 (N64) — Russ's Retro Game Corps Best Practice
- **Format**: Strictly uncompressed / extracted `.z64` (big-endian byte order).
- **Why Uncompressed**: In Russ's Retro Game Corps guides (including the *Android Emulation Starter Guide* and device-specific setup guides), keeping N64 games unzipped rather than leaving them in `.zip` or `.7z` archives is strongly recommended. Standalone emulators (such as Mupen64Plus FZ) and certain frontends (ES-DE) experience loading, parsing, or background extraction issues with compressed N64 archives.
- **Why `.z64` (Big-Endian)**: `.z64` files use big-endian byte ordering (the native format of the Nintendo 64 hardware), making them the universal standard across modern emulators and native PC/Android recompilation ports (Banjo-Kazooie, DKR-R, Starship, SpaghettiKart) without requiring on-the-fly byte-swapping.
- **Rule**: Never leave N64 games in `.zip` or `.7z` archives in `/storage/<SD_ID>/ROMs/n64/`.

### B. Nintendo DS (NDS)
- **Format**: Uncompressed `.nds`. Eliminates duplicate `.zip` containers and ensures instant discovery in DraStic and melonDS DS.

### C. 16-bit / 8-bit Cartridge Systems (SNES, GBA, Genesis, NES)
- **Format**: Standard ZIP archive using Deflate compression (`ZIP_DEFLATED`, `compresslevel=9`).
- **Archive Contents**: Exactly **one** ROM binary file directly at the root of the `.zip`. Never include nested subdirectories, `.txt` documentation, or patch notes inside the archive.
- **Naming Rule**:
  - SNES: `<Game Title>.sfc.zip` containing `<Game Title>.sfc`.
  - GBA: `<Game Title>.gba.zip` containing `<Game Title>.gba`.
  - Genesis: `<Game Title>.md.zip` containing `<Game Title>.md`.
- **Why Avoid `.7z` on Android Handhelds**:
  1. Standalone emulators frequently do not support `.7z`.
  2. RetroArch must decompress the full `.7z` into RAM/cache storage before booting, introducing launch lag.
  3. Community `.7z` distributions frequently contain nested subfolders that break automated frontend scraper matching.

### D. Python Repackaging Pipeline (7z / Zip -> Clean Uncompressed .z64)

```python
import py7zr, zipfile, os, shutil

def extract_to_clean_z64(in_archive: str, out_dir: str):
    """Extracts N64 archive to pure big-endian .z64 per RGC best practice."""
    if in_archive.lower().endswith(".7z"):
        with py7zr.SevenZipFile(in_archive, mode='r') as z:
            names = z.getnames()
            rom_entries = [n for n in names if n.lower().endswith(('.z64', '.n64', '.v64'))]
            if not rom_entries:
                raise FileNotFoundError("No ROM binary found in archive")
            target = rom_entries[0]
            z.extract(path=out_dir, targets=[target])
    elif in_archive.lower().endswith(".zip"):
        with zipfile.ZipFile(in_archive, mode='r') as z:
            names = z.namelist()
            rom_entries = [n for n in names if n.lower().endswith(('.z64', '.n64', '.v64'))]
            if not rom_entries:
                raise FileNotFoundError("No ROM binary found in archive")
            target = rom_entries[0]
            z.extract(target, path=out_dir)
```

### C. Disc-Based Systems
- **PS1, PS2, PSP, Dreamcast, Sega CD, Saturn**: Compressed `.chd` (CD-ROM/DVD MAME chdman format).
- **GameCube, Wii**: Compressed `.rvz` (Dolphin RVZ format with zstd and 128KB block size).
- **Original Xbox (hakuX)**: Sector-aligned XDVDFS `.iso` generated via `extract-xiso -c <game_folder> <target.iso>`. (See Section 10).

### D. Sony PlayStation Portable (PSP) CHD Staging & 60 FPS Optimization

1. **Extraction & MAME CHD Conversion**:
   - Extract raw `.iso` from `.7z` / `.zip` archive.
   - Convert to standard MAME UMD/DVD CHD format:
     ```powershell
     .\scratch\chdman.exe createdvd -i "<game>.iso" -o "<game>.chd" -f
     ```
   - Delete temporary `.iso` immediately to preserve host storage.

2. **Canonical SD Staging**:
   - Push to `/storage/<SD_ID>/ROMs/psp/<game>.chd`.
   - Update `/sdcard/ES-DE/gamelists/psp/gamelist.xml` with `<game>` metadata entry to ensure instant frontend discovery.

3. **PPSSPP Dynamic Framerate Unlocking**:
   - For titles with internal variable framerate limiters (e.g., *OutRun 2006*):
   - Inject per-game configuration into `/sdcard/PSP/SYSTEM/<GAME_ID>_ppsspp.ini`:
     ```ini
     [Graphics]
     GraphicsBackend = 3       # Vulkan
     InternalResolution = 4    # 4x Native (1920x1088 for 1080p AMOLED)
     AnisotropyLevel = 16

     [CPU]
     FastMemory = True
     LockedCPUSpeed = 444      # Overclocks emulated PSP CPU from 222/333MHz to maintain 60 FPS ceiling
     ```

---

## 2. On-Device Verification Protocol

Always verify archive integrity on the physical device over ADB:

```powershell
# 1. Push to canonical MicroSD path
adb -s <serial> push "<local_path>" "/storage/<SD_ID>/ROMs/<system>/<filename>"

# 2. Test archive integrity
adb -s <serial> shell "unzip -t '/storage/<SD_ID>/ROMs/<system>/<filename>'"

# 3. Verify zero errors detected in output
```

---

## 12. External Emulation Drive Health Pre-flight (Law 19)

Prior to executing multi-gigabyte batch writes, in-place conversions, or staging operations against external USB/SATA emulation storage (NTFS, exFAT, FAT32), verify volume health via PowerShell:

```powershell
# 1. Inspect volume operational status
Get-Volume -DriveLetter <Drive> | Select-Object DriveLetter, FileSystemLabel, HealthStatus, OperationalStatus

# 2. Non-destructive scan and fix if flagged
if ($vol.OperationalStatus -ne "OK") {
    Repair-Volume -DriveLetter <Drive> -OfflineScanAndFix
}

# 3. Confirm clean health before proceeding
Get-Volume -DriveLetter <Drive> | Select-Object OperationalStatus, HealthStatus
```

---

## 13. Multi-Core In-Place Cartridge Repackaging Toolchain

For 16-bit / 8-bit cartridge libraries (SNES `.sfc`, Genesis `.md`, Game Gear `.gg`, Master System `.sms`, 32X `.32x`), loose binaries waste NTFS cluster allocations and slow frontend directory parsing.

Use multi-threaded atomic in-place packaging with Deflate level 9:

```python
import os, sys, time, zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

def process_single_rom(file_path_str: str) -> tuple[bool, str, int, int]:
    f = Path(file_path_str)
    orig_size = f.stat().st_size
    target_zip = f.parent / f"{f.stem}.zip"
    temp_zip = f.parent / f"{f.stem}.tmp.zip"
    
    try:
        # Atomic write to temporary zip
        with zipfile.ZipFile(temp_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            zf.write(f, arcname=f.name)
            
        # In-memory integrity validation
        with zipfile.ZipFile(temp_zip, 'r') as zf:
            if zf.testzip() is not None:
                temp_zip.unlink(missing_ok=True)
                return False, f"Corruption in {f.name}", 0, 0
                
        # Promote temporary zip to target
        if target_zip.exists():
            target_zip.unlink()
        temp_zip.rename(target_zip)
        
        # Safely remove original uncompressed binary
        f.unlink()
        return True, f.name, orig_size, target_zip.stat().st_size
    except Exception as e:
        if temp_zip.exists():
            temp_zip.unlink(missing_ok=True)
        return False, str(e), 0, 0
```

---

## 14. GameCube & Wii NKIT Remediation Protocol (Law 20)

NKIT formats (`.nkit.iso`, `.nkit.gcz`, `.nkit.rvz`) strip partition garbage data and modify filesystem headers, breaking cryptographic Redump verification, failing Dolphin hash checks, and causing emulation crashes.

### Remediation Protocol:
1. **Audit Storage**:
   ```powershell
   Get-ChildItem -Path "<Path>\Nintendo - GameCube" -Recurse | Where-Object { $_.Name -match "\.nkit\." }
   ```
2. **Standard Conversion Pipeline**: Sourced authentic Redump ISOs must be converted directly to 1:1 lossless `.rvz` (zstd level 5, 128KB chunking):
   ```powershell
   npx dolphin-tool convert -i "<clean_dump>.iso" -o "<target>.rvz" -f rvz -c zstd -l 5 -b 131072
   ```
3. **Purge Defective NKITs**: Delete obsolete `.nkit.*` files once clean RVZ images are staged.
4. **Fast Local `DolphinTool.exe` Discovery & Mod Verification:**
   - Do **not** run recursive `C:\` or `AppData` scans for `DolphinTool.exe`. Check the cached `npx` binary first:
     ```powershell
     (Get-ChildItem "$env:LOCALAPPDATA\npm-cache\_npx\*\node_modules\@emmercm\dolphin-tool-win32-x64\dist\DolphinTool.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
     ```
   - Invoke `DolphinTool.exe convert -i <in> -o <out>.rvz -f rvz -c zstd -l 5 -b 131072`, then confirm with `header` and `verify`. On patched community mods/hacks (e.g., *MKWDX 10.5*, *Soulcalibur II Plus*), `Severity: Low` warnings (`update partition is missing`, `DATA partition is not correctly signed`, `unusual size`) are expected — treat as valid when `Convert rc=0`, `Block Size: 131072` / `Zstandard` / `Level: 5` / expected `Game ID` match, and zero `Medium`/`High` read errors occur.
   - Skip active browser downloads (`.crdownload` / `.part`) in `%USERPROFILE%\Downloads` until Chrome/browser finalizes the filename.

---

## 15. Wii Mod & Track Pack (Pulsar) State Synchronization

When deploying major community modifications (such as *Mario Kart Wii Deluxe X*):
1. **Disc Payload Staging**: Deploy `.wbfs` or `.rvz` directly to `<Drive>:\Games\Nintendo - Wii\Mario Kart Wii Deluxe X -Blue Edition-.wbfs`.
2. **Telemetry & Settings Sync**: Pulsar custom track settings, cup unlocks, and ghost telemetry reside at `/sdcard/Android/data/org.dolphinemu.dolphinemu/files/Wii/shared2/Pulsar/deluxeX/Settings.pul`.
3. **Dolphin Mirror**: Always sync `/sdcard/.../Pulsar/deluxeX/` to `<Drive>:\Dolphin Settings\Wii\shared2\Pulsar\deluxeX\` to preserve player records across platforms.
4. **ES-DE Gamelist Migration (Preserve Playtime):** On RP5, ES-DE gamelists live under `/sdcard/ES-DE/gamelists/<system>/gamelist.xml` (not `/storage/<SD_ID>/ES-DE/`). When upgrading a mod version or converting `.wbfs` → `.rvz` (e.g., MKWDX 10.0 → 10.5), update `<path>` and `<name>` in BOM-free UTF-8 while preserving existing `<playcount>`, `<playtime>`, and `<lastplayed>` values, and remove the prior ROM only after confirming byte-exact size of the new `.rvz` on `/storage/<SD_ID>/ROMs/<system>/`.

---

## 16. External Drive Recycle Bin Purge & Cluster Recovery Protocol (Law 22)

When pruning or replacing large disc images (PS2 `.chd`, GameCube `.rvz`, Xbox `.iso`) on external USB/SATA emulation drives, files often remain trapped in `<Drive>:\$RECYCLE.BIN`.

### A. PowerShell Expansion Trap
Never pass unescaped `$RECYCLE.BIN` in PowerShell commands:
- ❌ `python -c "import os; print(os.listdir('D:\$RECYCLE.BIN'))"` -> Evaluates to `D:\.BIN`
- ❌ `Clear-RecycleBin -DriveLetter D -Force` -> Fails with `Win32Exception: The system cannot find the path specified`
- ✅ Pass paths via single quotes or dedicated Python scripts: `Path("D:/$RECYCLE.BIN")`

### B. Deterministic Reclamation Script
```python
import shutil
from pathlib import Path

def purge_external_recycle_bin(drive_letter: str) -> int:
    bin_dir = Path(f"{drive_letter}:/$RECYCLE.BIN")
    if not bin_dir.exists():
        return 0
    freed_bytes = 0
    for sid_dir in bin_dir.iterdir():
        if sid_dir.is_dir():
            for item in sid_dir.iterdir():
                try:
                    if item.is_dir():
                        freed_bytes += sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                        shutil.rmtree(item, ignore_errors=True)
                    else:
                        freed_bytes += item.stat().st_size
                        item.unlink(missing_ok=True)
                except Exception as e:
                    print(f"Warning: Could not remove {item.name}: {e}")
    return freed_bytes
```

---

