---
name: workstation-tuning
description: >-
  Deterministic Windows 11 workstation optimization, Dell Precision 5560 telemetry
  pruning, MaxxAudio distortion shield verification, safe DriverStore pruning,
  Windows Defender dev exclusions, DISM cleanup, uv tooling, and rollback management.
---

# Workstation Tuning & Audio Shield Runbook

Use the targeted reference file for your task:

- **MaxxAudio, Dell Services, Background Apps & Rollback**: [services-and-audio.md](./references/services-and-audio.md)
  - MaxxAudio/Waves shield watchdog, Dell telemetry service pruning, OneNote/Phone Link/Gaming Services/Edge startup suppression, reversible rollback.
- **Defender, Drivers, Sleep, DISM, `uv` & LAN Transfers**: [drivers-network-and-dism.md](./references/drivers-network-and-dism.md)
  - Defender developer directory exclusions, Intel/Killer NIC & DriverStore governance, RTC wake timers, `DISM` cleanup, `uv` Python/tool management, `Robocopy /J` LAN transfers.
  - Windows Update no-auto-reboot policy, `WorkstationTuning_Guard` (4h/Startup drift guard), `WorkstationTuning_WeeklyMaintenance`, Intel DPST guard, and quiet-fan `Balanced` power plan governance.
  - Headless Windows 11 Pro RDP baseline (NLA, `Private` firewall, WDDM w/ AVC444 & HW encode **disabled**, ClearType, 60 fps `DWMFRAMEINTERVAL`, AC USB selective suspend off, `powercfg /qh` lid-close check, macOS Windows App notes).
