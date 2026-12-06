---
name: google-workspace-mcp
description: Sourcing, OAuth configuration, and operational runbook for the @dguido/google-workspace-mcp server. Outlines Google Cloud Auth Platform setup, desktop OAuth credentials, token lifecycle, and deterministic batch operations across Gmail, Google Drive, Calendar, Docs, and Sheets.
---

# Google Workspace MCP Runbook

On-demand entrypoint for operating `@dguido/google-workspace-mcp` across Gmail, Drive, Calendar, Docs, and Sheets.

## Core Invariants
- **Permission Guardrail (Law 23)**: Never execute mutating actions (`modify_email`, `delete_email`, `create_filter`, `batch_delete`) without explicit user confirmation.
- **Archive-First & Reversible Snapshots**: Prefer removing `INBOX` over trashing, and save pre-mutation snapshots to `docs/snapshots/gsuite_snapshot_YYYY-MM-DD.json` before bulk sweeps.

## Progressive Reference
- **GCP OAuth Setup, Auth Flow, Batch Triage & MCP Quirks**: [references/oauth-and-operations.md](references/oauth-and-operations.md)
