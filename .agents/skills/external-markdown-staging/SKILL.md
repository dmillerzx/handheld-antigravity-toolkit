---
name: external-markdown-staging
description: >-
  Stages sanitized, flush-left Markdown into the Windows clipboard via scripts/stage_clipboard.ps1.
  Use whenever drafting Markdown to paste into external web forms (GitHub, Discord, forums, bug trackers).
---

# External Markdown Staging Skill

Strips uniform leading indentation (4 spaces renders as a code block in GFM/CommonMark) and stages Markdown directly into the Windows clipboard.

## Procedure

1. Write content to a clean local file (e.g., `notes/` or a temp file).
2. Run:
   ```powershell
   .\scripts\stage_clipboard.ps1 -FilePath "path/to/content.md"
   ```
   Or inline: `.\scripts\stage_clipboard.ps1 -Text "### Header`r`n* Item"`
3. Delete any temp scratch file after staging, then tell the user on the first reply that flush-left Markdown is in their clipboard (`Ctrl+V`).

## Contributor Voice & Anti-AI Checklist

When drafting external issue/PR comments:

- **Ban AI templates:** No `### Root Cause Analysis`, `### Summary of Findings`, `### Suggested Fixes for Developers`, bold-definition bullet lists, decorative `---` dividers, or filler ("I hope this helps!").
- **Use a direct pattern:**
  - Context: *"Hey! Running into a crash on an Adreno 650 device (Retroid Pocket 5, Android 13) when launching."*
  - Targeted log snippet: 5–15 relevant lines in a fenced code block.
  - What was tested: plain description of repro steps.
  - Low-pressure close: *"Happy to provide more logs or test a patch if helpful; zero rush or obligation."*

## PowerShell Escape & Control-Byte Guard (`gh` CLI)

- Windows PowerShell 5.1 interprets backtick escapes in double quotes (e.g., `` `v `` becomes `\x0b`, corrupting `` `v0.14.x` ``).
- **Always** write GitHub issue/PR bodies and release notes to a UTF-8 file (`write_file` or single-quoted `@' ... '@`) and pass `--body-file` / `--notes-file` to `gh` — never inline backticks in `--body "..."` or `--notes "..."`.
- Reject stray control bytes (`[\x00-\x08\x0b\x0c\x0e-\x1f]`) before staging/posting, and verify live comments with `gh ... view`.

