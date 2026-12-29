# Defender, Drivers, Sleep, DISM, uv & LAN Transfers

## 7. Windows Defender High-Confidence Developer Directory Suite

Real-time file monitoring (`MsMpEng.exe`) severely degrades build throughput during git operations, Python tooling, and Android Gradle packaging. The following paths are verified safe for real-time exclusion:

- `%USERPROFILE%\Documents\AntigravityWorkingDir` (Workspace root)
- `%USERPROFILE%\.gradle` (Gradle daemon, JAR transforms & cache)
- `%USERPROFILE%\.android` (Android SDK debug keystores & configs)
- `%USERPROFILE%\.gemini` (Antigravity CLI runtime, logs, & transcripts)
- `%LOCALAPPDATA%\uv` (`uv` package and wheel cache)
- `%LOCALAPPDATA%\pip\cache` (Python wheel cache)
- `%LOCALAPPDATA%\npm-cache` (NPM dependency cache)
- `%LOCALAPPDATA%\Programs\Python` (Python runtime & site-packages)
- `C:\Builds` (Dedicated CMake/NDK/recomp scratch build root — use instead of `%TEMP%`)
- `%USERPROFILE%\Documents\ge` (GoldenEye recomp asset cache)

```powershell
$devPaths = @(
    "C:\Builds",
    "$HOME\Documents\AntigravityWorkingDir",
    "$HOME\.gradle",
    "$HOME\.android",
    "$HOME\.gemini",
    "$HOME\.local\bin",
    "$env:LOCALAPPDATA\uv",
    "$env:LOCALAPPDATA\pip\cache",
    "$env:LOCALAPPDATA\npm-cache",
    "$env:LOCALAPPDATA\Programs\Python",
    "$HOME\Documents\ge"
)
foreach ($p in $devPaths) {
    if (Test-Path $p) { Add-MpPreference -ExclusionPath $p -ErrorAction SilentlyContinue }
}
```

### Build Tool Process Exclusions & `BelowNormal` Priority (UI Responsiveness)
To prevent parallel C++/NDK builds (`clang++.exe`, `ninja.exe`, `cmake.exe`) from starving interactive apps (Windows Terminal, Chrome, `dwm.exe`) or triggering `MsMpEng.exe` scan overhead:
- **Defender Process Exclusions**: `Add-MpPreference -ExclusionProcess @('clang++.exe', 'ninja.exe', 'cmake.exe')`
- **Why `C:\Builds` still matters alongside `ExclusionProcess`**: Defender skips files opened directly by `clang++.exe`, `cmake.exe`, and `ninja.exe`, but non-excluded pipeline tools (`tar`, `python`, `dotnet`, `llvm-strip`, `llvm-readelf`, `git`) still trigger `MsMpEng.exe` scans when reading/writing GBs of scratch data in `%TEMP%`.
- **IFEO `BelowNormal` Priority**: Set `CpuPriorityClass = 5` (`DWORD`) under `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\<exe>\PerfOptions` for `clang++.exe` and `ninja.exe`.
- **Forbidden Broad / Stale Exclusions**: Never exclude `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`, `Downloads`, `Temp`, or stale/hook DLL paths (`amtlib.dll`, `SppExtComObjHook.dll`).
- **ReFS Dev Drive**: User does not currently have a dedicated drive for Dev Drive; do not propose or provision one unless explicitly asked.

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
- **Defender Exclusion**: Register `%USERPROFILE%\.local\bin` and `%LOCALAPPDATA%\uv` in Windows Defender exclusions to ensure zero-latency process invocation and wheel caching.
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

---

## 14. Unattended-Reboot Prevention, Drift Guard & Quiet-Fan Power Profile

1. **Windows Update No-Auto-Reboot Policy**:
   - Under `HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU`: `NoAutoUpdate = 0`, `AUOptions = 3` (Auto download and notify for install), `NoAutoRebootWithLoggedOnUsers = 1`, `AlwaysAutoRebootAtScheduledTime = 0`.
   - Under `HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings`: `RestartNotificationsAllowed2 = 1`.
2. **Automated Drift Guard (`WorkstationTuning_Guard`)**:
   - Registered via `workstation/scripts/register_workstation_guard_tasks.ps1` to run `workstation/scripts/guard_workstation_state.ps1` silently as `SYSTEM` at Startup and every 4 hours.
   - Re-enforces: Dell telemetry (`DellTechHub`, `DellClientManagementService` — skipped while `DellCommandUpdate` or `dcu-cli` is running so active scans/updates don't lose their backend service) `Manual`/`Stopped` while preserving `DPMService`; `GamingServices`/`GamingServicesNet` `Manual` (`Start=3`, graceful stop without killing packaged workers) + `\Microsoft\XblGameSave\XblGameSaveTask` disabled + Xbox services (`XboxService`, `XblAuthManager`, `XblGameSave`, `XboxNetApiSvc`) `Manual`/`Stopped` + `XboxPcAppFT` stopped; Windows Update no-auto-reboot keys; Windows DataCollection `AllowTelemetry=0`; Intel DPST disabled (via dynamically resolved user profile `Desktop\Scripts_and_Tools\dpst-control-1.0\dpst-control.ps1`); the custom `Balanced` power profile; **`logioptionsplus_agent` spin guard** (kills `logioptionsplus_agent` directly before restarting `OptionsPlusUpdaterService` if uptime `> 10 min` and lifetime average CPU `> 15%` of a core); and **`Peace.lnk` & `Send to OneNote.lnk` startup drift guard** (moves either back to `%LOCALAPPDATA%\WorkstationTuning\Startup_Backup\`, since Equalizer APO runs at the driver level without the Peace GUI and Office Click-to-Run periodically re-injects `Send to OneNote.lnk`).
3. **Weekly Maintenance (`WorkstationTuning_WeeklyMaintenance`)**:
   - Runs `workstation/scripts/weekly_maintenance.ps1` Sundays at 03:00 as `SYSTEM` to prune temp files (`>7 days`, with bottom-up empty directory cleanup) and run `DISM /StartComponentCleanup` when `PendingReboot` is `False`. Because it runs as `SYSTEM`, it enumerates `C:\Users\*\AppData\Local\Temp` rather than `$env:LOCALAPPDATA\Temp` (which resolves to `systemprofile`).
4. **Quiet-Fan vs. Headless `Balanced` Power Profile (`381b4222-f694-41f0-9685-ff5bb260df2e`)**:
   - Quiet-fan baseline (2.80 GHz): `workstation/configs/balanced_quiet_fan.pow` (`PROCFREQMAX`=`2800 MHz`, `PERFEPP` AC=`60%` / DC=`70%`). Pre-fix snapshot: `balanced_quiet_fan_pre_boost_fix.pow`.
   - Previous headless profile (3.60 GHz AC): `workstation/configs/balanced_headless_3600mhz_pre_4200.pow` (`PROCFREQMAX` AC=`3600 MHz`, `PERFEPP` AC=`40%`, `PERFINCTHRESHOLD` AC=`65%`, `PERFINCTIME`=`2`).
   - Active vertical-stand headless profile (4.20 GHz AC, updated 2026-12-27): `workstation/configs/balanced_headless_4200mhz_optimized.pow` (`PROCFREQMAX` AC=`4200 MHz` / DC=`2800 MHz`, `PERFEPP` AC=`30%` / DC=`70%`, `PERFINCTHRESHOLD` AC=`45%`, `PERFINCTIME` AC=`1`, `SYSCOOLPOL`=`0` Passive, `PROCTHROTTLEMAX`=`100%`, `PERFBOOSTMODE`=`3`, BIOS `ThermalManagement`=`Optimized`).
   - **Revert to quiet-fan 2.80 GHz baseline** (if fan noise rises): run `powercfg /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCFREQMAX 2800; powercfg /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFEPP 60; powercfg /SETACTIVE SCHEME_CURRENT` and revert the same two values in `workstation/scripts/guard_workstation_state.ps1` (otherwise the 4h guard reapplies 4200/30).
   - **Setting Interaction**: `PERFBOOSTMODE = 0` (Disabled) + `PROCTHROTTLEMAX = 99%` locks the i7-11800H to its 2.30 GHz base clock and makes `PROCFREQMAX` unreachable; use `PERFBOOSTMODE = 3` + `PROCTHROTTLEMAX = 100%` whenever capping boost via `PROCFREQMAX`.
   - **Persistence Invariant**: Never tune only in the Power Options GUI—always update `workstation/scripts/guard_workstation_state.ps1` and re-export `workstation/configs/balanced_quiet_fan.pow` so `WorkstationTuning_Guard` does not revert changes.
   - **Shared-Cooler dGPU Audit**: Because the Precision 5560 CPU and NVIDIA RTX A2000 share heatpipes, verify `nvidia-smi` shows `0 MiB` / `Disp.A: Off` / no active processes and `PCIe Link State Power Management = 2` when diagnosing idle fan noise.
5. **Win 11 26H2 AI/Widgets Policy Quirks & `dcu-cli` Checks**:
   - `HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI\DisableAIDataAnalysis = 1` (Recall off) writes cleanly and is guarded in `guard_workstation_state.ps1` (Section 10).
   - `HKLM:\SOFTWARE\Policies\Microsoft\Dsh\AllowNewsAndInterests` and `HKCU:\...\Explorer\Advanced\TaskbarDa` are ACL/UCPD-protected on Win 11 26H2 (`PermissionDenied`); do not retry or place them in `guard_workstation_state.ps1`.
   - `dcu-cli.exe /scan` requires starting `DellClientManagementService` temporarily (`guard_workstation_state.ps1` skips stopping it while `dcu-cli` runs) and returns exit code **`500`** (`NO_INVENTORIED_UPDATES_FOUND`) when 0 updates apply — stop `DellClientManagementService` afterward.

---

## 15. Headless Windows 11 Pro RDP Baseline (Mac Studio Access)

Target workstation: `L-PREC5560-00DM` (Dell Precision 5560, Win 11 Pro, `Realtek USB 2.5GbE Family Controller`, MAC `08-92-04-5F-A3-2D`, fixed IP `192.168.1.80` on UniFi Cloud Gateway Fiber).

1. **RDP & Hardware-Accelerated Codec Policy**:
   - `HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server` → `fDenyTSConnections = 0`
   - `HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp` → `UserAuthentication = 1` (NLA)
   - `TermService` → `Automatic` / `Running` (verify `0.0.0.0:3389` listening)
   - `HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services` → `AVCHardwareEncodePreferred = 0`, `AVC444ModePreferred = 0`, `bEnumerateHWBeforeSW = 0` (changed from `1` on 2026-12-24 for headless quiet-fan operation so RDP `dwm.exe` stays off the shared-cooler RTX A2000 dGPU; revert to `1` if heavier video scrolling over RDP needs WDDM HW acceleration. Disabling AVC HW encode + AVC444 avoids macOS Windows App `0x200d` / `DecodeToSurfaceTexture2D` `0x80004005` color corruption and drops over both UDP and TCP), `SelectNetworkDetect = 3` (disable Connect Time & Continuous Network Detect), `fDisablePNPRedir = 1` (skip unused PnP redirection).
   - `HwSchMode = 1` (HAGS disabled on 2026-12-27 so Optimus `dwm.exe` releases the RTX A2000 into `D3cold`), `NVDisplay.ContainerLocalSystem = Manual` / Stopped (does not affect `nvlddmkm` CUDA/gaming), `MinAnimate = 0`, `WindowsTerminal.exe` pinned to `GpuPreference=1;` (Intel UHD).
   - Unused headless hardware/services disabled (reversible): `Wi-Fi` & `Bluetooth Network Connection` adapters (`WlanSvc`/`bthserv` Manual), `Spooler`/`lfsvc` Manual, `Goodix MOC Fingerprint` & `Integrated Webcam` PnP devices disabled.
   - `HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations` → `DWMFRAMEINTERVAL = 15` (~60 fps)
   - `HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp` → `AllowFontAntiAliasing = 1` (explicit ClearType/font smoothing over RDP)
   - **macOS Microphone Passthrough Guard (2026-12-27):** `guard_workstation_state.ps1` §9 enforces `RDP-Tcp\fDisableAudioCapture = 0`, `HKLM\...\ConsentStore\microphone\Value = Allow`, and `AudioEndpointBuilder`/`Audiosrv`/`TermService` set to `Automatic` / `Running`. Physical `Microphone`/`InternalSpeaker` BIOS disables and `IntelAudioService`/`TISmartAmpService` (`Manual`) do **not** affect virtual RDP `Remote Audio` (`rdpendp.dll`). If a reconnect ever leaves the Windows meter moving while WASAPI delivers `AUDCLNT_BUFFERFLAGS_SILENT`, run `Restart-Service Audiosrv -Force` (do not put a periodic restart in the 4h guard so active calls are never dropped).
2. **Network Profile, Firewall & USB NIC Power**:
   - Keep `Ethernet` on `Private` network category (`Set-NetConnectionProfile -InterfaceAlias 'Ethernet' -NetworkCategory Private`).
   - Enable `RemoteDesktop-UserMode-In-TCP` and `RemoteDesktop-UserMode-In-UDP` scoped to `Private` only; leave `RemoteDesktop-Shadow-In-TCP` disabled.
   - Set `AllowComputerToTurnOffDevice = Disabled` and adapter-level `SelectiveSuspend = Disabled` on `Ethernet` (`Set-NetAdapterPowerManagement -Name Ethernet -SelectiveSuspend Disabled`, in addition to the EEE/Green Ethernet invariants in Section 8) and disable **AC USB selective suspend** in the active power plan (`powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0`) so the Realtek USB 2.5GbE controller does not idle-suspend without bouncing the link. Note: WMI may still report `SelectiveSuspend=Enabled` until the next link bounce/reboot; setting `PnPCapabilities = 24` (`0x18`) on its adapter class key (`HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}\0008`) persists power-management disable without dropping an active RDP session.
3. **Modern Standby `LIDACTION` Verification Quirk**:
   - `powercfg /q SCHEME_CURRENT SUB_BUTTONS LIDACTION` omits current indices on S0 Low Power Idle laptops; verify with `powercfg /qh`:
     - Set: `powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0; powercfg /setactive SCHEME_CURRENT`
     - Assert: AC `0x00000000` (Do Nothing), DC `0x00000001` (Sleep).
4. **Client & Headless Caveats**:
   - **macOS Client:** Use Microsoft **Windows App** (`<WORKSTATION_IP>`, user `<USER>`). RDP creates a virtual display automatically (no dummy plug needed); Parsec/Sunshine/RustDesk require a software VDD or USB-C EDID dummy plug once monitors are removed.
   - **Windows Hello-only (`DevicePasswordLessBuildVersion = 2`):** Test RDP password sign-in before disconnecting displays.
   - **VPN:** Verify OpenVPN remains split-tunneled so `192.168.1.x` LAN traffic is not captured.
   - **BIOS (verified via `root\dcim\sysman\biosattributes` WMI, 2026-12-27; pre-change snapshot `configs/system_backup/bios_snapshot_2026-12-27_pre_headless_perf.json`):** `PrimaryBattChargeCfg = PrimAcUse`, `ThermalManagement = Optimized`, `WakeOnDock = Enabled`, `WakeOnAc = Enabled`, `WakeOnLan = LanOnly`, `TelemetryAccessLvl = Disabled`, `DellCoreService = Disabled`, `PowerOnLidOpen = Disabled`; unattended boot (`WarningsAndErr = ContWrnErr`, `DockWarningsEnMsg = Disabled`, `PowerWarn = Disabled`); unused firmware hardware off (`Camera`, `FingerprintReader`, `WirelessLan`, `BluetoothDevice`, `Touchscreen`, `Microphone`, `InternalSpeaker`, `KeyboardIllumination` = `Disabled`); recovery bloat off (`SupportAssistOSRecovery`, `BIOSConnect`, `FOTA` = `Disabled`, `AutoOSRecoveryThreshold = OFF`).
5. **RDP Typing Lag / Pre-Reboot dGPU Verification**:
   - Before attributing RDP typing lag to `bEnumerateHWBeforeSW = 0` or the quiet-fan CPU cap, run live checks (do not rely on registry values alone):
     - Confirm LAN RTT with `Test-Connection <CLIENT_IP> -Count 3` (expect `0 ms` on wired 2.5GbE).
     - Run `nvidia-smi` to verify the dGPU is actually asleep (`0 MiB`). Until a reboot after flipping `bEnumerateHWBeforeSW = 0`, existing sessions can leave `dwm.exe`, `WindowsTerminal.exe`, and shell processes pinned to the RTX A2000 at `P0` (~`16 W` / `60°C`).
   - If typing still feels sluggish *after* reboot with the dGPU idle, pin `WindowsTerminal.exe` to **Power saving (Intel UHD Graphics)** in Windows Graphics Settings before considering reverting `bEnumerateHWBeforeSW` to `1`.
   - **Verified Post-Reboot Baseline (2026-12-29):** Even with `HwSchMode = 1`, `bEnumerateHWBeforeSW = 0`, `NVDisplay.ContainerLocalSystem = Stopped`, and `WindowsTerminal.exe` pinned to `GpuPreference=1;`, `nvidia-smi` still lists 8 Optimus `C+G` handles (`dwm.exe`, `explorer.exe`, `WindowsTerminal.exe`, `StartMenuExperienceHost.exe`, `SearchHost.exe`, `ShellExperienceHost.exe`, `TextInputHost.exe`, `Photos.exe`) at `P8` (`7.60 W`, `28 MiB`, `48°C` idle; spikes to `69°C` via shared-heatpipe bleed under 100% CPU builds). Similarly, `Get-NetAdapterPowerManagement -Name Ethernet` still reports `SelectiveSuspend=Enabled` post-reboot while `PnPCapabilities=24` and `AllowComputerToTurnOffDevice=Disabled` enforce no power-down. Treat these as normal baseline, not tuning regressions.
6. **Headless Backup Access, dGPU Container & Updater Hygiene (2026-12-27)**:
   - **OpenSSH Server (`sshd`)**: `OpenSSH.Server~~~~0.0.1.0` installed (`Automatic / Running`, port `22`), `OpenSSH-Server-In-TCP` scoped strictly to **`Private`** LAN as a CLI fallback if RDP/DWM hangs.
   - **Measured dGPU drop**: Stopping `NVDisplay.ContainerLocalSystem` immediately dropped idle RTX A2000 draw from `100 MiB / 10.51 W` to `0 MiB / 7.76 W` without affecting `nvlddmkm` CUDA/gaming.
   - **Disabled redundant updater/nag tasks**: `\Apple\AppleSoftwareUpdate`, `\PDFXChangeAutoUpdate`, `\MicrosoftEdgeUpdateTaskMachineCore`, `\MicrosoftEdgeUpdateTaskMachineUA`, `\Mozilla\Zen Default Browser Agent F0DC299D809B9700`, `\IUM-F1E24CA0-B63E-4F13-A9E3-4ADE3BFF3473` (legacy Intel Update Manager), `\CCleanerSkipUAC - <USER>`, and `\SoftLanding\...\ActionCenterRefreshForExpirationTask-*`. (Kept `Patch My PC` and browser security updaters active.)
   - **Headless Service & Autostart Pass (2026-12-27, guarded in `guard_workstation_state.ps1` §11)**:
     - Set to `Manual` / `Stopped` (15): `SessionSvc`, `WbioSrvc`, `StiSvc`, `TISmartAmpService`, `cplspcon`, `IntelAudioService`, `NVWMI`, `WSAIFabricSvc`, `whesvc`, `WMIRegistrationService`, `jhi_service`, `igfxCUIService2.0.0.0`, `TrkWks`, `GameInputRedistService`, and `IntelGraphicsSoftwareService` (registry `Start = 3`, effective on next boot/SCM reload).
     - Disabled 7 MS telemetry/CEIP/Feedback tasks (guarded in `guard_workstation_state.ps1` §6): `Consolidator`, `UsbCeip`, `MareBackup`, `Microsoft Compatibility Appraiser Exp`, `StartupAppTask`, `DmClient`, `DmClientOnScenarioDownload` (kept `SdbinstMergeDbTask` enabled).
     - Removed from `HKCU:\Run`: `com.squirrel.slack.slack` (backed up to `%LOCALAPPDATA%\WorkstationTuning\Startup_Backup\run_removed_2026-12-27.json`).
     - **Explicitly kept active/untouched**: `OpenVPNService`, `OpenVPNServiceInteractive`, `OpenVPN-GUI` (OpenVPN actively used), `WSLService`, `WslInstaller` (WSL2 dev work), `WSearch`, `SysMain`, `CoworkVMService`.

---

## 16. Native Dell BIOS WMI Management (No `DellBIOSProvider` Required)

On this workstation, `Install-Module DellBIOSProvider` fails in Windows PowerShell 5.1 because `$env:PSModulePath` resolves PowerShell 7's `Install-Module` (`Get-PackageProvider` not found). Use Dell's native WMI namespace (`root\dcim\sysman\biosattributes`) directly instead—zero install, works over RDP/SSH.

- **Read attributes**: `Get-CimInstance -Namespace root\dcim\sysman\biosattributes -ClassName EnumerationAttribute` (and `IntegerAttribute`).
- **Write attribute** (`SecHandle` is `[byte[]]@(0)`, **not** `SecHnd`):
```powershell
$iface = Get-CimInstance -Namespace root\dcim\sysman\biosattributes -ClassName BIOSAttributeInterface
Invoke-CimMethod -InputObject $iface -MethodName SetAttribute -Arguments @{
    SecType        = [uint32]0
    SecHndCount    = [uint32]0
    SecHandle      = [byte[]]@(0)
    AttributeName  = 'WakeOnAc'
    AttributeValue = 'Enabled'
}
```
Verify `Status = 0` and read back the updated `EnumerationAttribute.CurrentValue`.
