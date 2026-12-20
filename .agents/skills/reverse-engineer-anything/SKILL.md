---
name: reverse-engineer-anything
description: Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA, and build agent environments (AgentEnv bundles) of web applications from a live instance or a capture. Use shipped-artifact or requested runtime evidence to explain features, compare versions, decompile code, or guide a reconstruction. Skip REA for ordinary source-repository architecture analysis.
metadata:
  version: "59"
---

# REA (Reverse Engineer Anything)

Use REA when a claim depends on a shipped binary or package, decompilation, requested runtime evidence, or comparison with behavior not established by available source. Skip REA for ordinary source-repository analysis.

## Core Routing & Guardrails
- **Connect only when needed**: If REA tools are available, proceed directly to the target without running diagnostics/setup first. CLI fallback for JS/ASAR: `npx -y rea-agents@latest analyze-javascript-application /abs/path --json`.
- **Target routing**:
  - ASAR / JS / Electron tree: `analyze_javascript_application`
  - ZIP/APK/IPA/MSIX/AppX/DMG/PyInstaller/Bun: `open_binary` -> `inspect_artifact`
  - Android APK code/classes: `inspect_android_package`
  - Managed PE/CLI: `inspect_managed_artifact`
  - Firmware: `inspect_firmware_regions` / `extract_firmware`
  - Native binary / runtime: `open_binary` / runtime observation tools
  - Web app / AgentEnv: `capture_web_application` / `inspect_web_environment`

## Progressive References (Read Before Proceeding)
- **Full REA Workflow, Tool Selection, Evidence & Safety Rules**: [`references/full-guide.md`](./references/full-guide.md)
- **Connection & Recovery**: [`references/connection-and-recovery.md`](./references/connection-and-recovery.md)
- **Native, .NET NativeAOT & ESP32 Artifacts**: [`references/native-and-artifacts.md`](./references/native-and-artifacts.md)
- **Android Applications**: [`references/android-applications.md`](./references/android-applications.md)
- **JavaScript / Electron Applications**: [`references/javascript-applications.md`](./references/javascript-applications.md)
- **Runtime Observation**: [`references/runtime-observation.md`](./references/runtime-observation.md)
- **Evidence Workflows**: [`references/evidence-workflows.md`](./references/evidence-workflows.md)
- **AgentEnv Web Environments**: [`references/environments.md`](./references/environments.md)
