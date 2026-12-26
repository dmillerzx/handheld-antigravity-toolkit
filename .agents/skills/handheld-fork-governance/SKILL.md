---
name: handheld-fork-governance
description: >-
  Standardized runbook and governance protocols for maintaining downstream Android
  handheld ports (e.g., DKR-R, BanjoRecomp-Android). Covers upstream sync,
  standalone APK packaging, CMake library targets, CI host test flakes, AppStream
  metadata sync, Vulkan scissor clamping, frame pacing, and haptic teardown.
---

# Downstream Handheld Fork Governance & Release

Use the targeted reference file for your task:

- **Fork Governance, AppStream Sync & Upstream CI**: [ci-and-release-governance.md](./references/ci-and-release-governance.md)
  - Upstream sync, standalone APK releases, CMake targets, `PG013`, `ruff` preflight, AppStream `VERSION` atomic sync (Law 16), upstream `pull_request_target` CI triage (Law 17), Git patch streaming.
  - Hybrid external CMake-NDK + Gradle `jniLibs` APK packaging (`outrun2-decomp`), active `build-android*` cache selection, `src_ssx3` Git-Bash `build_apk.sh` env/`VERSION_CODE` recipe, `CMakeCache.txt` `CMAKE_STRIP` + `zipfile` `.so` verification, JDK discovery, WSL CRLF script execution, PowerShell `gh api | ConvertFrom-Json`.
  - Canonical 12-badge README bar, branch-pinned CI badges, pre-release-only repo/Obtainium sync, lightweight BYOD static-recomp Android CI (`lfs: true`, `aapt2`/`javac`), and `>1 MB` fork audit.
- **Native Port Engineering Standards**: [native-port-engineering.md](./references/native-port-engineering.md)
  - Vulkan mobile scissor rect clamping (`VUID-00282`), launcher/adaptive mipmap icons, FIFO frame pacing, guest virtual memory & `ChrSet` indexing, haptic lifecycle teardown, SAF folder-picker (`ACTION_OPEN_DOCUMENT_TREE`) onboarding, external `Android/data/<pkg>/files/*.log` mirroring, and `.test` clean-install verification.
  - End-to-end controller-to-UI regression testing (no bypassed pad mappers), adjacent guest struct & full `.bss` cell-table extent clamping, split guest-global sync, balanced display push/pop & unconditional matrix unwind, cross-runtime `call(0x...)` service parity, multi-preset menu reproduction, zero-dep Android JNI background-thread `HttpURLConnection` bridge, and Android touch-overlay layout editor / headless visual QA invariants.
  - ARM Mali (`0x13B5`) single-threaded Vulkan PSO safety + startup breadcrumbs, and avoiding shader-gen header `DEPENDS` (`vk_context.hpp`).
