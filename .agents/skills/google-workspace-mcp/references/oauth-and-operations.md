# Google Workspace MCP Setup & Operations

## 1. Architecture & Capabilities

Connects Antigravity directly to Google Workspace REST APIs via `@dguido/google-workspace-mcp`:
- **Gmail (15 tools)**: `search_emails`, `modify_email` (batch archive/label up to 1,000 threads per call), `create_filter`, `list_labels`, `get_or_create_label`, `delete_email`.
- **Google Drive (31 tools)**: `search`, `get_storage_quota`, `batch_delete`, `move_item`, `empty_trash`.
- **Calendar (7 tools)**: `list_events`, `create_event`, `find_free_time`.
- **Docs & Sheets (25 tools)**: Full document, spreadsheet, and slide creation/formatting.

---

## 2. Google Cloud Platform (GCP) OAuth Setup

1. **Create Project**: In Google Cloud Console, create project `Antigravity MCP`.
2. **Enable APIs**: Enable `Gmail API`, `Google Drive API`, `Google Calendar API`, `Google Docs API`, `Google Sheets API`, `People API` under **APIs & Services -> Library**.
3. **Google Auth Platform (Consent Screen)**:
   - User type: **External** | App name: `Antigravity MCP` | Developer contact & **Test Users**: user email.
4. **Desktop OAuth Client**:
   - **Clients -> + CREATE CLIENT** -> **Desktop app** (`Antigravity Desktop Client`).
   - Checkbox *"Use this client for an AI-powered agent"*: **LEAVE UNCHECKED** (avoids verification questionnaires in testing mode).
   - Download `client_secret_*.json`.

---

## 3. Staging & One-Time Authentication Flow

1. Save credentials:
   ```powershell
   Copy-Item "C:\Users\<user>\Downloads\client_secret_*.json" "C:\Users\<user>\.config\google-workspace-mcp\credentials.json" -Force
   ```
2. Run local auth server:
   ```cmd
   npx -y @dguido/google-workspace-mcp auth
   ```
3. Loopback server listens on `http://127.0.0.1:9731/oauth2callback`; click **Advanced -> Go to Antigravity MCP (unsafe)**, grant scopes, and tokens cache to `~/.config/google-workspace-mcp/tokens.json`.

---

## 4. Antigravity MCP Configuration (`~/.gemini/config/mcp_config.json`)

```json
{
  "mcpServers": {
    "google-workspace": {
      "command": "cmd.exe",
      "args": ["/c", "npx", "-y", "@dguido/google-workspace-mcp"],
      "env": {
        "GOOGLE_CLIENT_ID": "<CLIENT_ID>",
        "GOOGLE_CLIENT_SECRET": "<CLIENT_SECRET>"
      }
    }
  }
}
```

---

## 5. Batch Email Triage Protocols

- **Batch Archival (Remove `INBOX` label, up to 1,000 thread IDs/call)**:
  ```json
  {"name": "modify_email", "arguments": {"threadId": ["<id1>", "<id2>"], "removeLabelIds": ["INBOX"]}}
  ```
- **Auto-Filing into Labels**:
  ```json
  {"name": "modify_email", "arguments": {"threadId": ["<id1>"], "addLabelIds": ["<LabelId>"], "removeLabelIds": ["INBOX"]}}
  ```
- **Persistent Filter Creation**:
  ```json
  {"name": "create_filter", "arguments": {"criteria": {"query": "subject:(receipt OR invoice OR \"order confirmation\")"}, "action": {"addLabelIds": ["<LabelId>"], "removeLabelIds": ["INBOX"]}}}
  ```

---

## 6. Safety & Non-Mutating Permission Invariant

1. **Permission Guardrail (Law 23)**: Never execute mutating actions (`modify_email`, `delete_email`, `create_filter`, `batch_delete`) without explicit affirmative user confirmation.
2. **Archive-Only Baseline**: Prefer removing `INBOX` rather than trashing messages so 100% searchability is retained with zero data loss risk.
3. **Google Drive Non-Destructive & Link-Sharing Boundary**: Reorganize only — never delete Drive files, and do not revoke legacy `anyoneWithLink` permissions (`Share/ViPER4Android`, `Images/Tarotbox.ai`, `Old Docs/Lighting Reps`) unless explicitly requested.

---

## 7. Bulk Cleanup, Reversibility & MCP Quirks

1. **Pre-Mutation Reversible Snapshot**: Before bulk Gmail/Drive/Calendar/Contacts changes, save a JSON snapshot to `docs/snapshots/gsuite_snapshot_YYYY-MM-DD.json` containing Gmail labels, filters, `INBOX`/`STARRED` metadata, Drive owned file metadata, Calendar recurring masters, and Contacts connections/groups.
2. **`CATEGORY_UPDATES` Age Guard**: Never sweep `category:updates` without `older_than:30d` (or an explicit automated-sender allowlist). Always run a post-sweep check on `newer_than:30d -in:inbox -category:promotions -category:social -category:forums` (excluding automated labels) to restore recent medical, billing, or human threads.
3. **Action-State & `IMPORTANT` Hygiene**:
   - Use `01 - Action` and `02 - Waiting` state labels for triage rather than leaving items in `INBOX`.
   - Strip `IMPORTANT` bloat from archived mail with `is:important -in:inbox -is:starred`.
4. **MCP Tool Limits & Quirks**:
   - `search_emails` paginates at 50 messages per JSON response; for multi-thousand-thread sweeps, batch via Gmail REST `messages/batchModify` (1,000 IDs/call) using `~/.config/google-workspace-mcp/tokens.json`.
   - `empty_trash` cancels in headless MCP calls due to a built-in confirmation guard; `delete_item` moves files to 30-day Trash.
   - `remove_permission` (`permissionId: "anyoneWithLink"`) removes public links on owned files, but cannot override permissions inherited from externally owned parent folders.
   - `update_calendar` is not exposed and `update_event` lacks `removeGoogleMeet`. When `~/.config/google-workspace-mcp/tokens.json` has `https://www.googleapis.com/auth/calendar` scope, use Calendar v3 `PATCH` (`calendars/{id}` for `timeZone`; `calendars/{id}/events/{eventId}?conferenceDataVersion=1` with `{"conferenceData": null}` on the event or recurring master to strip Meet links), refreshing via `credentials.json` if expired.
   - `search_emails` with `label:"01 - Action"` / `label:01-action` (user labels containing spaces/dashes) can return false empty results, and calling `search_emails` with only `labelIds` fails with `At least one search parameter required`. Verify exact counts via Gmail REST `GET /gmail/v1/users/me/labels/{labelId}` (`messagesTotal` / `threadsTotal`).
5. **Catch-All `Unsubscribe` Filter Exclusions**: Generic `"unsubscribe"` / `"opt-out"` filters trap GitHub (`notifications@github.com`, `noreply@github.com`), GCP (`CloudPlatform-noreply@google.com`), `USPSInformeddelivery@email.informeddelivery.usps.com`, `creditkarma.com`, and `bge.com` because their footers contain `"unsubscribe"`. Always exclude them alongside transactional senders.
6. **`get_status` Expired-Access-Token False Positive & Batch Size**:
   - If `get_status` reports `Issues: token_file, api_validation` while `tokens.json` has a valid `refresh_token`, run a read-only call (e.g., `search_emails`) to trigger auto-refresh before re-running `auth`. Testing-mode GCP OAuth apps expire refresh tokens every ~7 days (`599057s`).
   - **Long-Lived MCP Cache After Re-Auth**: Re-running `npx @dguido/google-workspace-mcp auth` updates `tokens.json` on disk (clearing `token_file`), but an already-running stdio MCP server keeps its old OAuth client in memory (`api_validation: invalid_grant`) until the session restarts. Direct REST scripts reading `tokens.json` from disk work immediately. Monitor 7-day expiry proactively via `python scripts/check_agy_health.py` (warns at `<= 24h` remaining with zero API calls).
   - Keep `modify_email` thread batches to `~25` IDs per call to avoid partial `UNKNOWN` failures.
   - Route device/thermostat alerts (e.g., `donotreply@networkthermostat.com`) into `Autani / Alerts` (`Label_22`) rather than creating separate alert labels.
7. **Saved MCP Output Parsing (`raw_decode`)**: Large MCP tool outputs spilled to `.system_generated/steps/*/output.txt` append trailing pagination text (`More results available. Use pageToken: ...`) after the closing `}`. Parse them with `json.JSONDecoder().raw_decode(text[text.find('{'):])` instead of `json.loads()`.
8. **Filter Consolidation & Subdomain Drift**: When consolidating filters, only merge pure `from`-only rules (`criteria` keys subset of `{'from', 'excludeChats'}`) with identical `(addLabelIds, removeLabelIds, forward)` actions; keep `query`-scoped rules separate. Track known sender variants (e.g., `RocketMortgage@e.rocketmortgage.com` alongside `t.rocketmortgage.com`; `WALMARTONLINE@e-deliverygroup.com` in `Orders / Receipts`).
9. **Drive & Security Audit Checks**: Flag `.git/` or `.venv/` directories synced inside Drive, enabled legacy Gmail `POP`/`IMAP` protocols, and any Drive files containing plaintext credentials/keys (never echo or commit discovered secrets in logs, snapshots, or HTML reviews).
10. **Calendar `list_events` & Birthday Dedup**: MCP `list_events` defaults to `orderBy: "startTime"`, which fails if `singleEvents: false`; pass `orderBy: "updated"` (or query Calendar REST without `orderBy`). Before deleting duplicate recurring birthdays on `primary`, inspect `eventType` (`default` vs `birthday`) and `birthdayProperties` (`type: "self"` vs `contact`) so Contacts-synced birthdays are preserved.
11. **People API (Contacts) Quotas & Grouping**: Bulk `updateContact` hits HTTP `429 RESOURCE_EXHAUSTED` around ~120–130 writes/min—throttle (`~0.15s` spacing / `<= 2` workers) and always pass `updatePersonFields=phoneNumbers` so unrelated fields are never overwritten. System group `contactGroups/family` rejects API `members:modify` (use a user-owned group like `Family & Relatives`), and use word-boundary regex (`\b...\b`) when auto-grouping contacts to prevent substring false positives.
