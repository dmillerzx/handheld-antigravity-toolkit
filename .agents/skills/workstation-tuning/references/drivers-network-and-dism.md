# Defender, Drivers, Sleep, DISM, uv & LAN Transfers

## 7. Windows Defender High-Confidence Developer Directory Suite

Real-time file monitoring (`MsMpEng.exe`) severely degrades build throughput during git operations, Python tooling, and Android Gradle packaging. The following paths are verified safe for real-time exclusion:

- `%USERPROFILE%\Documents\AntigravityWorkingDir` (Workspace root)
- `%USERPROFILE%\.gradle` (Gradle daemon, JAR transforms & cache)
- `%USERPROFILE%\.android` (Android SDK debug keystores & configs)
- `%USERPROFILE%\.gemini` (Antigravity CLI runtime, logs, & transcripts)
- `%LOCALAPPDATA%\pip\cache` (Python wheel cache)
- `%LOCALAPPDATA%\npm-cache` (NPM dependency cache)
- `%LOCALAPPDATA%\Programs\Python` (Python runtime & site-packages)
- `%USERPROFILE%\Documents\ge` (GoldenEye recomp asset cache)

```powershell
$devPaths = @(
    "$HOME\Documents\AntigravityWorkingDir",
    "$HOME\.gradle",
    "$HOME\.android",
    "$HOME\.gemini",
    "$env:LOCALAPPDATA\pip\cache",
    "$env:LOCALAPPDATA\npm-cache",
    "$env:LOCALAPPDATA\Programs\Python",
    "$HOME\Documents\ge"
)
foreach ($p in $devPaths) {
    if (Test-Path $p) { Add-MpPreference -ExclusionPath $p -ErrorAction SilentlyContinue }
}
```

---

## 8. Hardware Driver Governance & Low-Latency Network Invariants

1. **Vendor Reference Preference**: Dell OEM packages on the Precision 5560 are frozen on obsolete branches. Always prefer official vendor reference packages:
   - **NVIDIA GPU**: Maintain official NVIDIA Production Branch (Enterprise) drivers (currently `610.60` with CUDA 13.3 and WDDM 3.2).
   - **Intel UHD iGPU**: Maintain direct Intel Arc & Iris Xe reference packages (`32.0.101.7088`+) to avoid DWM memory leak regressions.
   - **Intel Wireless**: Maintain direct Intel PROSet Wi-Fi 6 (`24.40.x`+) and Bluetooth suites for optimal latency.
   - **Storage**: Western Digital PC SN810 NVMe relies on Windows 11 inbox `stornvme.sys` (do not install legacy OEM miniports).
2. **Realtek USB 2.5GbE Dock Stability**:
   - Dell dock Ethernet adapters (RTL8156/RTL8153) experience sleep disconnects if energy-saving features are enabled. Ensure the following advanced adapter properties remain enforced:
     - `Energy-Efficient Ethernet = Disabled`
     - `Idle Power Saving = Disabled`
     - `Green Ethernet = Disabled`

---

## 9. Power Plan Sleep Preservation (Dock & Network Wake Guard)

Connected Dell USB-C docks, network adapters, and Windows Update tasks enable AC wake timers by default, causing laptops to wake unexpectedly overnight while docked.

### Enforcement Command:
```powershell
# Disable RTC wake timers on AC power
powercfg /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 0
powercfg /SETACTIVE SCHEME_CURRENT

# Verify both AC and DC are disabled (0x00000000)
powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE
```

---

## 10. Post-Reboot Component Store Servicing (`DISM`)

When Windows Update stages cumulative security updates (e.g. KB5132061), the Component-Based Servicing (CBS) stack sets `RebootRequired` and locks WinSxS component manifests. Running `DISM /StartComponentCleanup` while a reboot is pending causes servicing deadlocks.

### Execution Protocol (`workstation/scripts/post_reboot_cleanup.ps1`):
1. **Assert Reboot Complete**: Verify that `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired` and CBS `RebootPending` do not exist.
2. **Execute Cleanup**: Run `dism.exe /Online /Cleanup-Image /StartComponentCleanup` to flush superseded packages.
3. **Purge Stale Temp Files**: Remove user temporary files older than 7 days.
4. **Invariant Re-Check**: Validate `lock_audio_services.ps1`, `DPMService` status, and Dell telemetry suppression.

---

## 11. High-Speed AI Tooling Architecture (`uv`)

To prevent bloating the system Python 3.12 environment with CUDA wheels and heavy machine learning dependencies, maintain Astral's high-speed `uv` package manager in user scope:

- **Binary Location**: `%USERPROFILE%\.local\bin\uv.exe`
- **PATH Requirement**: Ensure `C:\Users\<user>\.local\bin` is prioritized in User `PATH`.
- **Defender Exclusion**: Register `%USERPROFILE%\.local\bin` in Windows Defender exclusions to ensure zero-latency process invocation.
- **Workflow**: Create isolated project environments via `uv venv` and `uv pip install` instead of installing globally.

---

## 13. Unbuffered LAN Media Transfers (`Robocopy /J`) & Jellyfin TMDB Standards

When transferring multi-hundred-gigabyte media collections across 2.5GbE/1GbE LAN to network storage (`\\<IP>\Media\Movies`):

1. **Unbuffered I/O**: Use `robocopy "$source" "$dest" "$file" /J /R:3 /W:5 /NP /NDL /NFL` to prevent OS file cache exhaustion and buffer bloat.
2. **Jellyfin Movie Scraping Standard**: In each movie directory, generate a standardized `movie.nfo` with the official TheMovieDatabase (TMDB) ID:
   ```xml
   <?xml version="1.0" encoding="utf-8" standalone="yes"?>
   <movie>
     <title>Movie Title</title>
     <year>YYYY</year>
     <tmdbid>XXXXX</tmdbid>
   </movie>
   ```
3. **Deterministic Multi-Point Audit**: Run `workstation/scripts/audit_db_movies.ps1` to assert exact byte match (`srcLen == dstLen`), Matroska EBML signature (`0x1A 0x45 0xDF 0xA3`), and tail seek readability before any source cleanup.
