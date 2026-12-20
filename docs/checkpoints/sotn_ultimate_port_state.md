# SOTN Ultimate Native Android Port — State & Checkpoint Runbook

> **Checkpoint Timestamp**: 2026-11-14T15:45:00-05:00  
> **Status**: IN PROGRESS (Phase 5: Android APK Compilation)  
> **Author**: Antigravity Assistant + User  

---

## 1. Executive Summary & Architecture

The objective is to produce a **standalone native Android port (`.apk`)** of **Castlevania: Symphony of the Night** combining:
1. **SOTN Ultimate (v1.4)**:
   - Sega Saturn exclusive content: Underground Garden (`te1`), Cursed Prison (`te2`), Inverted Underground Garden (`te3`), Inverted Cursed Prison (`te4`), Saturn Maria playable character (`maria`), Saturn Richter (`ric2`), Saturn weapons (`weapon2`), secret Yousei lyrics, and redbook music.
   - PSP *Dracula X Chronicles* content: Full English voice dub / revised script, Japanese dub, PSP Maria playable character (`maria2`), and optional Maria boss fight (`cenp`).
   - QoL: Default stereo, bug fixes, 1st-visit Saturn Entrance shaft.
2. **SymphonyRecomp Android Engine (`sergiomanzur/SymphonyRecomp`)**:
   - Built on `RecompOne` (PS1 static binary recompiler).
   - Translates PS1 MIPS machine code directly into high-performance, strongly-typed native C#.
   - Runs natively on ARM64 Android with true 16:9 widescreen, physical gamepad autoconfig, and touch overlays.

---

## 2. Host Environment & Toolchain State

All necessary SDKs and runtimes have been installed and verified on this machine:

| Component | Path / Version | Status |
|---|---|---|
| **.NET SDK** | `10.0.404` (`Microsoft.DotNet.SDK.10`) | Installed & Verified |
| **.NET Workloads** | `android` (36.1.118), `wasm-tools` | Installed & Verified |
| **Android SDK** | `C:\Android\Sdk` | Verified |
| **Android Platform** | `platforms;android-36` | Installed & Verified |
| **Java JDK** | `C:\Program Files\Microsoft\jdk-17.0.21.21-hotspot` (JDK 17) | Verified |
| **RecompOne Engine** | `src_symphony_recomp\RecompOne\RecompOne.sln` | Built with 0 Errors |

---

## 3. Disc Asset & Staging Paths

* **Source Archive**: `%USERPROFILE%\Downloads\Castlevania Symphony of the Night (Ultimate v1.4)(JP Script Add-on).7z`
* **Extracted Staging**:
  * `staging\sotn_ultimate\Castlevania Symphony of the Night (Ultimate v1.4)\Castlevania Symphony of the Night (Ultimate v1.4).bin` (704,762,688 bytes, MD5: `901d74656aedbd8da3050d6a3716f32f`)
  * `staging\sotn_ultimate\Castlevania Symphony of the Night (Ultimate v1.4)\Castlevania Symphony of the Night (Ultimate v1.4).cue`
* **Hardlinked Recomp Disc Location**:
  * `src_symphony_recomp\disc\Castlevania Symphony of the Night (Ultimate v1.4).bin`
  * `src_symphony_recomp\disc\Castlevania Symphony of the Night (Ultimate v1.4).cue`

---

## 4. Overlay & Configuration Schema

* **Recompiler Configuration**: `src_symphony_recomp\config_ultimate\SoTN_Ultimate.json`
* **Function Maps**: `src_symphony_recomp\config_ultimate\funcmaps\*.json` (196 overlays configured with 662 patches applied).
* **Key Mappings**:
  * `te1` -> `ST/TE1/TE1.BIN` @ `0x80180000` (Underground Garden)
  * `te2` -> `ST/TE2/TE2.BIN` @ `0x80180000` (Cursed Prison)
  * `te3` -> `ST/TE3/TE3.BIN` @ `0x80180000` (Inverted Underground Garden)
  * `te4` -> `ST/TE4/TE4.BIN` @ `0x80180000` (Inverted Cursed Prison)
  * `maria` -> `BIN/MARIA.BIN` @ `0x8013C000` (Saturn Maria)
  * `maria2` -> `BIN/MARIA2.BIN` @ `0x8013C000` (PSP Maria)
  * `ric2` -> `BIN/RIC2.BIN` @ `0x8013C000` (Saturn Richter)
  * `selric2` -> `BIN/SELRIC2.BIN` @ `0x8018C000` (Character Select Screen)
  * `cenp` -> `BIN/CENP.BIN` @ `0x80180000` (PSP Maria Boss Encounter, 281 functions)
  * `weapon2` -> `BIN/WEAPON2.BIN` @ `0x80178000` (Saturn Weapons)

---

## 5. Active Pipeline State & Progress

* **Stage 1 (Environment Setup)**: COMPLETE
* **Stage 2 (Disc Ingestion & Probing)**: COMPLETE
* **Stage 3 (Autoconfiguration & Function Map Generation)**: COMPLETE
* **Stage 4 (C# Code Generation)**: COMPLETE
  - Output directory: `src_symphony_recomp\generated\` (196 overlays, including `te1`–`te5`, `maria`, `maria2`, `ric2`, `selric2`, `w0_*`, `w1_*`, `cenp`, `Entry.cs`).
* **Stage 5 (Android APK Compilation)**: **CURRENTLY RUNNING** (`task-931`).

---

## 6. How to Resume if Interrupted (Emergency Playbook)

If the session disconnects, restarts, or hits usage limits, run these exact commands in PowerShell:

### Step 1: Check Code Generation Status
```powershell
Get-ChildItem src_symphony_recomp\generated\*.cs | Measure-Object | Select-Object Count
```
*Expected: 196 files.*

### Step 2: Trigger APK Build
```powershell
powershell -ExecutionPolicy Bypass -File scratch/build_apk.ps1
```
The compiled signed APK will land at:
`src_symphony_recomp\bin\Release\net10.0-android\com.blacklabelhq.sotn-Signed.apk`

### Step 3: Deploy & Test on Retroid Pocket 5 via ADB
```powershell
platform-tools\adb.exe -s <SERIAL> install -r src_symphony_recomp\bin\Release\net10.0-android\com.blacklabelhq.sotn-Signed.apk
```
