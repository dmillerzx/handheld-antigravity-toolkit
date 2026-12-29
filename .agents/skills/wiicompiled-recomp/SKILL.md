---
name: wiicompiled-recomp
description: >-
  Runbook for WiiCompiled and DriftDroid static recompilation targets (Mario Kart
  Wii / MKWDX Pulsar mods) across Windows host translation and Android ARM64 NDK
  cross-compilation. Covers exact Translator.Cli flag chains, Kamek/Pulsar patch
  ordering, Windows-to-ELF .S blob fixes, zero-dep bcrypt.dll Wii disc decryption,
  and 16 KB ELF verification.
---

# WiiCompiled & DriftDroid Static Recompilation Runbook

On-demand runbook for translating Wii `main.dol` + `StaticR.rel` + Kamek/Pulsar `Code.pul` mods and cross-compiling generated C++/ASM shards for Android ARM64 (`arm64-v8a`, Cortex-A77, RP5).

## Core Invariants
- **Strict Copyright & Scratch Hygiene:** Never copy, stage, or commit retail `.iso`/`.wbfs`/`.rvz`, `main.dol`, `StaticR.rel`, `Code.pul`, or mod assets into any git repo. Run all spikes inside Defender-excluded `C:\Builds\<spike_dir>` (never `%TEMP%`) and delete `C:\Builds\<spike_dir>` completely when done (leaving `%USERPROFILE%\Downloads` untouched).
- **Mandatory `Translator.Cli` Metadata & Shard Chain:** Always pass `--output-metadata generated/base_translation_output.json` to `translate-recursive`, `--translation-output-metadata generated/base_translation_output.json` to `emit-base-manifest` (prevents `MAP.txt` split-switch `bctr` entries from splitting owning functions and mis-homing Kamek patches), `--base-manifest` + `--base-translation-output-metadata` to `translate-mod`, and `--resolved-profile` + `--retro-cpp-dir` to `emit-build-shards` (omitting them silently emits `mod functions: 0`).
- **Windows Host -> Android ELF Cross-Compile Guard:** Set `$env:MKW_TRANSLATOR_ELF = "1"` before running `Translator.Cli` on Windows (or guard `AssemblyBlobWriter.cs:30`) so `.S` blob wrappers emit `.section .rodata,"a",@progbits` instead of COFF `.section .rdata,"dr"`, and link with `-Wl,-z,max-page-size=16384`.

## Progressive Reference
- **Full Pipeline, Kamek/Pulsar Fixes, `bcrypt.dll` Decryption & ARM64 Link Audit:** [`references/pipeline-and-android.md`](./references/pipeline-and-android.md)
