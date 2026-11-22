---
name: rp5-provisioning
description: >-
  Retroid Pocket 5 provisioning checklist, standalone 3D emulator injection specs,
  package ID reference, Obtainium channels, and the 29 Laws of Schema Verification
  & Device Standards. Activate when modifying setup_rp5.py, provision_all.ps1,
  emulator configs, or verifying device laws.
---

# Retroid Pocket 5 Provisioning & Device Standards

On-demand reference for RP5 provisioning, emulator package IDs, and the 29 Laws.

## References

- **Provisioning Checklist, Emulator Specs & Package IDs**: [provisioning-and-packages.md](./references/provisioning-and-packages.md)
- **The 29 Laws of Schema Verification & Device Standards**: [29-laws.md](./references/29-laws.md)

## Quick Script Reference

- Status check: `python scripts/setup_rp5.py --serial <SERIAL> --status`
- Dry run: `python scripts/setup_rp5.py --serial <SERIAL> --dry-run`
- Never run `setup_rp5.py --all`, `--hardware`, or `provision_all.ps1` autonomously on the daily-driver RP5; use surgical, targeted operations only.
