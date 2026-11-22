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
- **Native Port Engineering Standards**: [native-port-engineering.md](./references/native-port-engineering.md)
  - Vulkan mobile scissor rect clamping (`VUID-00282`), launcher/adaptive mipmap icons, FIFO frame pacing, guest virtual memory & `ChrSet` indexing, haptic lifecycle teardown.
