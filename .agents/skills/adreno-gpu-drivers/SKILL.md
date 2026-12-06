---
name: adreno-gpu-drivers
description: >-
  Sourcing, verification, and deployment runbook for Qualcomm Adreno 650 Mesa Turnip
  GPU drivers on the Retroid Pocket 5 (Snapdragon 865). Outlines the Adreno 650 driver
  hierarchy, AdrenoTools injection workflows, and native Android port rendering boundaries.
---

# Qualcomm Adreno 650 (Snapdragon 865) GPU Driver Runbook

On-demand entrypoint for Adreno 650 (`a6xx`) GPU driver management on the Retroid Pocket 5 (Android 13 / SM8250).

## Core Invariants
- **Adreno 6xx vs. 7xx**: Never deploy `a7xx`-only Turnip builds as primary drivers on the RP5; always verify `meta.json` compatibility.
- **Root-Level `meta.json` Packaging**: AdrenoTools loaders must resolve `libraryName` from `meta.json` without mandating an `arm64-v8a/` subfolder.
- **Shader Cache & Cooling**: Clear the target emulator's shader cache when switching drivers and keep the fan on **Smart Fan** (Mode 4) or **Sport Fan**.

## Progressive Reference
- **Full Driver Matrix, App Boundaries & ADB Verification**: [references/driver-matrix-and-boundaries.md](references/driver-matrix-and-boundaries.md)
