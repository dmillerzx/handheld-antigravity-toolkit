---
name: chrome-cdp-automation
description: Runbook and automation toolchain for driving authenticated Google Chrome tabs via Chrome DevTools Protocol (CDP port 9222) on Windows. Use whenever the user requests web automation, DOM inspection, data extraction, or UI testing inside an existing authenticated browser session.
---

# Chrome CDP Automation Runbook (Windows)

On-demand entrypoint for attaching to and automating authenticated Google Chrome sessions on Windows (`localhost:9222` or Chrome 136+ `chrome-devtools-mcp --autoConnect`).

## Core Invariants
- **Chrome 136+ Rule**: Do not clone default profiles or force `--remote-debugging-port` against the default profile; use `chrome://inspect/#remote-debugging` + `chrome-devtools-mcp --autoConnect` (or a dedicated `AntigravityDebug` profile).
- **Human-in-the-Loop**: Never bypass CAPTCHAs, hardware tokens, or passkeys; pause for user completion.

## Progressive Reference
- **Launch Modes (A/B/C), Endpoint Verification & Playwright Examples**: [references/cdp-launch-and-playwright.md](references/cdp-launch-and-playwright.md)
