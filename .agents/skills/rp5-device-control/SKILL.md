---
name: rp5-device-control
description: >-
  Deterministic hardware and UI interaction runbook for the Retroid Pocket 5 (RP5).
  Covers OLED display sleep management, UIAutomator XML element interaction
  (scripts/android_ui.py), kernel evdev controller injection, SAF/Flutter quirks,
  focus preflight, and OLED display calibration.
---

# Retroid Pocket 5 Device Control

Use the targeted reference file for your task:

- **OLED Sleep, UIAutomator, Evdev, SAF & Focus Guardrails**: [ui-and-input.md](./references/ui-and-input.md)
  - OLED sleep (`mWakefulness=Dozing`), `scripts/android_ui.py`, gamescope evdev injection, Flutter `null root node`, SAF MediaStore indexing, `mCurrentFocus` preflight, rotation lock, `KEYCODE_BACK` guard.
- **OLED Display Calibration & OdinTools**: [display-calibration.md](./references/display-calibration.md)
  - Wide-gamut saturation (`0.90` / `0.70` sRGB), color temperature, OdinTools automation.
