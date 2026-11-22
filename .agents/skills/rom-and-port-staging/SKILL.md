---
name: rom-and-port-staging
description: >-
  Standardized runbook and toolchain for packaging and staging ROMs (uncompressed
  .z64/.nds, Deflate .zip, .rvz, .chd, trimmed Xbox XISO), deploying native
  Android port profiles (Perfect Dark, GoldenEye, SOTN, LibUltraShip, N64Recomp),
  and managing external emulation drives.
---

# ROM Packaging & Native Port Staging

Use the targeted reference file for your task instead of loading everything at once:

- **Cartridge, Disc Packaging & External Drive Hygiene**: [cartridge-and-disc-packaging.md](./references/cartridge-and-disc-packaging.md)
  - N64 (`.z64` big-endian, never `.zip`/`.7z`), NDS (`.nds`), 8/16-bit Deflate `.zip`, Disc `.chd`, PSP 60 FPS, GC/Wii NKIT prohibition & 1:1 Redump `.rvz`, Pulsar Wii mods, Drive Health (`Get-Volume`), Recycle Bin cluster recovery.
- **Native Android Ports, LibUltraShip & SAF/AMOLED Standards**: [native-ports-and-libultraship.md](./references/native-ports-and-libultraship.md)
  - Perfect Dark (`libpd.so`), SM64 ALO, Sonic Mania (`Data.rsdk`), GoldenEye 007 Recomp, CannonBall, LibUltraShip/Torch (`*.o2r`), APK icon injection, SAF DocumentsUI staging, AMOLED black pillarbox & touch suppression, SOTN Ultimate.
- **N64Recomp, RT64 & Downstream Fork Standards**: [recomp-and-fork-standards.md](./references/recomp-and-fork-standards.md)
  - RT64 Adreno 650 rendering, input mutex & deadzones, Android handheld profiles, Obtainium direct URLs, fork discoverability & CI permissions.
- **Original Xbox (hakuX) & Xbox Series X Dev Mode**: [xbox-and-devmode.md](./references/xbox-and-devmode.md)
  - Sector-aligned XDVDFS `.iso` (`extract-xiso -c`), ES-DE `%DATA%=%ROMSAF%`, Xbox 4:3 geometry, XBSX2 multi-pass texture blending, Melee UWP (`ucf 1`).

## Quick Packaging Cheatsheet

| System | Canonical Format |
| :--- | :--- |
| N64 | Uncompressed big-endian `.z64` (never `.zip`/`.7z`) |
| NDS | Uncompressed `.nds` |
| 8-bit / 16-bit | Deflate `.zip` (level 9, 1 game per archive, never `.7z`) |
| PS1 / PS2 / PSP / DC / Saturn | `.chd` |
| GameCube / Wii | `.rvz` (zstd level 5, 128KB chunks; never `.nkit.*`) |
| Original Xbox (hakuX) | Trimmed XDVDFS `.iso` via `extract-xiso -c` |
