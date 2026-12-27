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
- **Strict Copyright & Scratch Hygiene:** Never copy, stage, or commit retail `.iso`/`.wbfs`/`.rvz`, `main.dol`, `StaticR.rel`, `Code.pul`, or mod assets into any git repo. Run all spikes inside `%TEMP%\<spike_dir>` and delete `%TEMP%\<spike_dir>` completely when done (leaving `%USERPROFILE%\Downloads` untouched).
- **Mandatory `Translator.Cli` Metadata Chain:** Always pass `--output-metadata generated/base_translation_output.json` to `translate-recursive`, and pass both `--base-manifest` and `--base-translation-output-metadata` to `translate-mod`—omitting either causes `emit-build-shards` to fail with `Required shard input is missing`.
- **Windows Host -> Android ELF Cross-Compile Guard:** `AssemblyBlobWriter.cs:30` emits COFF `.section .rdata,"dr"` when `Translator.Cli` runs on Windows, which Android NDK Clang rejects (`error: unknown flag`). Convert/guard `.S` blob wrappers to `.section .rodata,"a",@progbits` for ELF targets and link with `-Wl,-z,max-page-size=16384`.

## Progressive Reference
- **Full Pipeline, Kamek/Pulsar Fixes, `bcrypt.dll` Decryption & ARM64 Link Audit:** [`references/pipeline-and-android.md`](./references/pipeline-and-android.md)
