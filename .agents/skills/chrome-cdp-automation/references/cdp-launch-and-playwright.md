# Chrome CDP Launch Modes & Playwright Runbook (Windows)

## 1. Launching Chrome with CDP Remote Debugging

### Mode A: Dedicated Persistent Profile (Recommended for Isolated Automation)
Preserves logins, cookies, and local storage in a dedicated workspace directory without conflicting with other running instances:
```powershell
.\.agents\skills\chrome-cdp-automation\scripts\launch_chrome_debug.ps1 -Port 9222
```
Or directly via PowerShell:
```powershell
Start-Process "chrome.exe" -ArgumentList @(
    "--remote-debugging-port=9222",
    "--user-data-dir=$env:LOCALAPPDATA\Google\Chrome\User Data\AntigravityDebug",
    "--no-first-run",
    "--no-default-browser-check"
)
```

### Mode B: Attaching to Default Chrome Profile (Legacy)
1. Completely close all running instances of Chrome.
2. Launch Chrome with the debug port:
   ```powershell
   Start-Process "chrome.exe" -ArgumentList "--remote-debugging-port=9222"
   ```

### Mode C: Modern Chrome (136+) In-Browser Debugging & `chrome-devtools-mcp` (Recommended for Active Sessions)
Starting in Chrome 136+, Chrome silently blocks `--remote-debugging-port` when launched against the default user profile, and copying the profile directory breaks LevelDB locks and Windows App-Bound Encryption.
1. Instruct the user to navigate to `chrome://inspect/#remote-debugging` and check **"Allow remote debugging for this browser instance"**.
2. Launch `chrome-devtools-mcp` in auto-connect mode:
   ```powershell
   npx -y chrome-devtools-mcp@latest --autoConnect
   ```
3. Communicate via MCP JSON-RPC over stdio (`list_pages`, `select_page`, `evaluate_script`, `click`, `take_snapshot`).
4. Terminate the background MCP process immediately upon task completion.

---

## 2. Verifying Endpoint & Discovering Open Tabs

- **Check CDP Health**: `Invoke-RestMethod -Uri "http://localhost:9222/json/version"`
- **List Open Tabs**:
  ```powershell
  python .agents/skills/chrome-cdp-automation/scripts/cdp_interact.py --list
  ```
  Or: `Invoke-RestMethod -Uri "http://localhost:9222/json/list" | Select-Object id, title, url`
- **Chrome 136+ `DevToolsActivePort` Fallback (when `/json/list` returns `404` or `playwright` is absent)**:
  - Read `%LOCALAPPDATA%\Google\Chrome\User Data\DevToolsActivePort` (line 1 = port, line 2 = `/devtools/browser/<id>`) and connect directly via Python `websockets` using `Target.getTargets`, `Target.attachToTarget` (`flatten: true`), and `Runtime.evaluate`.

---

## 3. Driving Tabs via Playwright over CDP

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:9222")
    context = browser.contexts[0]
    page = context.pages[0] if context.pages else context.new_page()
    print(f"Connected to: {page.title()} ({page.url})")
    # page.click("button#submit")
    # page.screenshot(path="active_tab.png")
```

---

## 4. Human-in-the-Loop Protocol (MFA, Passkeys & CAPTCHA)

1. **Security Challenges**: Never attempt to programmatically bypass CAPTCHAs, hardware tokens (YubiKey), or biometric passkeys.
2. **User Hand-off**: Pause execution and prompt the user to complete the check on-screen.
3. **Resumption**: Once the destination URL loads, resume automated execution.
