# MaxxAudio, Dell Services, Background Apps & Rollback

## 1. MaxxAudio / Waves Audio Shield Watchdog

Dell laptops with Realtek audio drivers automatically re-enable Waves MaxxAudio background processing, causing heavy dynamic range compression and output distortion on external monitors and DACs.

### Architecture
- **Watchdog Scheduled Task**: `MaxxAudioShield_AntiDistortion`
- **Trigger**: Runs at system startup (boot) and user logon as `SYSTEM`.
- **Target Services Forced to Start=4 (Disabled)**:
  - `RtkAudioUniversalService`
  - `WavesAudioService`
  - `WavesSysSvc`
  - `RtkAudUService` (if present)
  - `WavesSvc` (if present)

### Verification Command:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\lock_audio_services.ps1
```
Confirms that Peace Equalizer APO (PID active, `peace.txt`, RNNoise VST plugin) is healthy and Waves services remain stopped.

### Equalizer APO `UpdateChecker` Logon Delay
Equalizer APO's built-in `EqualizerAPOUpdateChecker` scheduled task runs `C:\Program Files\EqualizerAPO\UpdateChecker.exe -a` at logon with no delay. Even with `RunOnlyIfNetworkAvailable` enabled, Task Scheduler may treat virtual/initializing adapters as connected before Wi-Fi and DNS finish initializing after a reboot, throwing `Host equalizerapo.sourceforge.io not found`. Add a 60-second (`PT1M`) logon trigger delay:

```powershell
$task = Get-ScheduledTask -TaskName 'EqualizerAPOUpdateChecker'
$trigger = $task.Triggers[0]
$trigger.Delay = 'PT60S'
Set-ScheduledTask -TaskName 'EqualizerAPOUpdateChecker' -Trigger $trigger | Out-Null
```

---

## 2. Dell Precision 5560 Service Boundary & Memory Reclamation

### The Boundary Law (Updated 2026-12-24: Headless Dock-Only Mode)
- **Headless Mode**: `L-PREC5560-00DM` now runs headless on the dock Ethernet (no external monitors, speakers, DAC, or USB peripherals attached). `DPMService`, `DDPMNetworkKVMService`, and `OptionsPlusUpdaterService` are set to `Manual` (stopped) and `EqualizerAPOUpdateChecker` is `Disabled` (reversible — re-enable if peripherals/DAC return). `MaxxAudioShield_AntiDistortion` remains active to prevent Waves bloat.
- **PRUNE**: `DellTechHub` and `DellClientManagementService`. Spawns up to 7 child telemetry subagents (`Dell.TechHub.Instrumentation.SubAgent`, `Dell.CoreServices.Client`, `Dell.TechHub.Analytics.SubAgent`, etc.) consuming **~1.3 GB of physical RAM**.

### Execution Command:
```powershell
# Set services to Manual
Set-Service -Name DellTechHub -StartupType Manual
Set-Service -Name DellClientManagementService -StartupType Manual
Stop-Service -Name DellTechHub, DellClientManagementService -Force

# Terminate lingering telemetry subagents
Get-Process | Where-Object { $_.ProcessName -like "Dell.TechHub*" -or $_.ProcessName -eq "Dell.CoreServices.Client" -or $_.ProcessName -eq "Dell.UCA.Manager" } | Stop-Process -Force
```

---

## 3. OneNote Quick Note & Phone Link Background Suppression

### OneNote Tray Icon
Office Click-to-Run repopulates `Send to OneNote.lnk` in the user's startup folder on logon unless explicitly disabled via the Office options registry key:
```powershell
Set-ItemProperty -Path "HKCU:\Software\Microsoft\Office\16.0\OneNote\Options\Other" -Name "EnableMemoryTrayMenuItem" -Value 0 -Type DWord -Force
Set-ItemProperty -Path "HKCU:\Software\Microsoft\Office\16.0\OneNote\Options\Other" -Name "EnableMemoryShortcut" -Value 0 -Type DWord -Force
Remove-Item -Path "$([System.Environment]::GetFolderPath('Startup'))\Send to OneNote.lnk" -Force -ErrorAction SilentlyContinue
Stop-Process -Name onenotem -Force -ErrorAction SilentlyContinue
```

### Phone Link Background Permission
```powershell
$phoneReg = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications\Microsoft.YourPhone_8wekyb3d8bbwe"
Set-ItemProperty -Path $phoneReg -Name "Disabled" -Value 1 -Type DWord -Force
Set-ItemProperty -Path $phoneReg -Name "DisabledByUser" -Value 1 -Type DWord -Force
Set-ItemProperty -Path "HKLM:\SOFTWARE\Policies\Microsoft\Windows\System" -Name "EnableMmx" -Value 0 -Type DWord -Force
Stop-Process -Name PhoneExperienceHost -Force -ErrorAction SilentlyContinue
```

### Additional Preserved Services, Startup & Downloads Boundaries
- **PRESERVE**: Keep `BoxUpdateSvc` and `LogiSyncStub` untouched (do not move to `Manual`).
- **SUPPRESS AT LOGON**: `DingTalklite` (`run_removed_2026-12-20.json`) and `com.squirrel.slack.slack` (`run_removed_2026-12-27.json`) are removed from `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` (reversible backups in `%LOCALAPPDATA%\WorkstationTuning\Startup_Backup\`). `OpenVPN-GUI` is **kept** active (user uses OpenVPN).
- **Downloads Organization Boundary**: Never delete files in `%USERPROFILE%\Downloads`, and never move or modify game downloads (ROMs, APKs, decomps, `XBVault`), `.torrent` files, or torrent folders. Only organize non-game, non-torrent loose files into the existing `Documents\`, `Installers\`, and `Media\` subfolders.

---

## 4. Reversible Rollback Protocol

Every service modification is non-destructive and tracked against the pre-tuning baseline snapshot in `configs/system_backup/services_snapshot_pre_tuning.json`.
To restore any service back to its exact original state:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\rollback_services_and_optimizations.ps1
```
Or preview changes safely without applying:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\rollback_services_and_optimizations.ps1 -WhatIf
```

---

## 5. Installing New Dev Tooling Without Undoing the Tuning

Before installing anything that adds services, scheduled tasks, startup entries, or a hypervisor (Visual Studio, WSL2, Docker, vendor tools):

1. **Baseline first** (read-only): `.\scripts\snapshot_workstation_state.ps1 -Save configs\system_backup\state_<date>_before-<tool>.json`
2. **Install**, preferring user-scope / no-restart options and the smallest workload (e.g. VS Build Tools `VCTools`, not full VS).
3. **Diff**: `.\scripts\snapshot_workstation_state.ps1 -Compare <baseline.json>` lists added/changed services, tasks, startup entries, memory, hypervisor state, and the AGENTS.md section-10 invariants (DPMService running, Dell telemetry services Manual, MaxxAudioShield task present).
4. **Prune** only what the diff shows is new telemetry/updater noise: set to `Manual` rather than deleting, record the change, never touch `DPMService`.
5. **WSL2**: keep `%USERPROFILE%\.wslconfig` capped (host: 31.7 GB RAM / 16 logical CPUs -> `memory=10GB`, `processors=8`, `swap=2GB`, `autoMemoryReclaim=gradual`, `sparseVhd=true`). Apply with `wsl --shutdown`. Enabling Virtual Machine Platform turns the hypervisor on; note it in the diff.
6. Optional, user-approval only: Defender exclusions for build directories (speeds builds, lowers protection).

---

## 6. Microsoft Gaming Services & COM Embedding Suppression

Microsoft Gaming Services (`GamingServices`, `GamingServicesNet`) automatically register ETW custom triggers and are repeatedly re-awakened by the background COM helper `XboxPcAppFT.exe -Embedding`.

### Enforcement Architecture
- **Registry Start Type**: Force `GamingServices` and `GamingServicesNet` to `Start = 3` (Manual) in `HKLM:\SYSTEM\CurrentControlSet\Services\GamingServices` and `GamingServicesNet`. Do **not** set `Start = 4` (Disabled) or `Stop-Process -Force` on `gamingservices.exe` — Windows `StateRepository` treats a disabled/crashed `WIN32_PACKAGED_PROCESS` as broken and automatically reinstalls it (`Event 7045`) back to `Automatic` (`Start = 2`).
- **Scheduled Task**: Disable `\Microsoft\XblGameSave\XblGameSaveTask`.
- **COM Helper Termination**: Kill `XboxPcAppFT.exe` and gracefully `Stop-Service` on `GamingServicesNet`, `GamingServices`, `XboxService`, `XblAuthManager`, `XblGameSave`, and `XboxNetApiSvc`. (To remove the ETW-triggered service permanently if Xbox/Store games are unused, uninstall the `Microsoft.GamingServices` Appx package.)
- **Current Host State (2026-12-27):** `Microsoft.GamingServices` (`39.120.8001.0`, not provisioned) was removed via `Remove-AppxPackage -AllUsers` because ETW repeatedly re-woke `GamingServices`/`GamingServicesNet`/`XblAuthManager` even after `guard_workstation_state.ps1` stopped them. Both services are gone and Xbox services stay `Stopped / Manual`. Reinstall if ever needed: `winget install 9MWPM2CQNLHN`.

```powershell
# Force registry start type to Manual (3) and stop gracefully
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\GamingServices" -Name "Start" -Value 3 -Type DWord -Force
Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\GamingServicesNet" -Name "Start" -Value 3 -Type DWord -Force

Stop-Process -Name XboxPcAppFT -Force -ErrorAction SilentlyContinue
foreach ($s in @('GamingServicesNet', 'GamingServices', 'XboxService', 'XblAuthManager', 'XblGameSave', 'XboxNetApiSvc')) {
    Set-Service -Name $s -StartupType Manual -ErrorAction SilentlyContinue
    Stop-Service -Name $s -Force -ErrorAction SilentlyContinue
}
Disable-ScheduledTask -TaskPath "\Microsoft\XblGameSave\" -TaskName "XblGameSaveTask" -ErrorAction SilentlyContinue
```

---

## 12. Microsoft Edge Startup Boost & Background Preload Suppression

Microsoft Edge automatically injects `MicrosoftEdgeAutoLaunch_*` into `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` and preloads background processes on user logon even when Edge is not in use.

### Enforcement Command:
```powershell
# Remove auto-launch Run key
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' | 
    Get-Member -MemberType NoteProperty | 
    Where-Object { $_.Name -like 'MicrosoftEdgeAutoLaunch*' } | 
    ForEach-Object { Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name $_.Name -Force }

# Disable Startup Boost and background extensions via Group Policy registry
$edgePolicy = "HKCU:\SOFTWARE\Policies\Microsoft\Edge"
if (-not (Test-Path $edgePolicy)) { New-Item -Path $edgePolicy -Force | Out-Null }
Set-ItemProperty -Path $edgePolicy -Name "StartupBoostEnabled" -Value 0 -Type DWord -Force
Set-ItemProperty -Path $edgePolicy -Name "BackgroundModeEnabled" -Value 0 -Type DWord -Force
```

---

## 13. Unattended App Removal & PowerShell Audit Hygiene

1. **Bounded Uninstaller Timeouts & Per-User Fallback**:
   - Uninstall MSI-backed helpers silently with `msiexec.exe /x {GUID} /qn /norestart`.
   - Never invoke an unverified `.exe` uninstaller with `Start-Process -Wait` unconditionally; wrap with `WaitForExit(15000)` and terminate if it blocks on a modal UI prompt (e.g., `G2MUninstall.exe`).
   - For per-user `%LOCALAPPDATA%` apps whose uninstaller requires GUI interaction, kill active processes, unregister matching scheduled tasks, delete `%LOCALAPPDATA%\<App>`, and remove `HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\<App>`.
2. **`Set-Service -Name` Array Pitfall**:
   - Unlike `Stop-Service -Name`, `Set-Service -Name` only accepts a single `[string]` (passing an array throws `ParameterBindingException`). Always iterate with `foreach ($s in @(...))`.
3. **Fast Audit Scanning & PS 5.1 `.Count` Guard**:
   - Avoid `Get-ChildItem $env:USERPROFILE -Recurse` or PowerShell regex over raw `.exe` byte arrays; target specific directories (e.g. `$env:LOCALAPPDATA\Packages` for WSL `ext4.vhdx`) and use Python for binary string checks.
   - In Windows PowerShell 5.1, `($items | Where-Object { ... }).Count` returns `$null` when 0 or 1 item matches (`$null -eq 0` evaluates to `False`). Always wrap filtered results in `@(...)` before reading `.Count`.
4. **Admin-Context `winget` & Direct MSI Fallback**:
   - Because `EnableLUA = 0` (UAC disabled) on this workstation, all interactive tokens carry the `Administrators` group (even `RunLevel Limited` tasks). Exclude `Spotify.Spotify` (uses built-in updater) and `SoftSea.WBFStoISO` (reports `Unknown` installed version) from `winget` batches; do not re-run `Anthropic.Claude` if it already succeeded with *"Restart the application to complete the upgrade"*.
   - **foobar2000 (x86 only)**: Always preserve the x86 install (`C:\Program Files (x86)\foobar2000`) for plugin compatibility; do not use `winget` (`PeterPawlowski.foobar2000` defaults to x64). Update using the Authenticode-verified official x86 installer (`foobar2000_v<ver>.exe /S /D=C:\Program Files (x86)\foobar2000`). Note: `Illustrate Ltd` uses short-lived Microsoft Trusted Signing certs (valid via RFC 3161 timestamp), so `X509Chain.Build` against `Now` falsely returns `NotTimeValid`. If `Get-AuthenticodeSignature` cannot autoload `Microsoft.PowerShell.Security`, verify via `wintrust.dll` `WinVerifyTrust` (`0x00000000` = Valid).
   - When `GitHub.cli` lags on `winget`, verify `cli/cli` latest release via GitHub API and install the SHA256-verified official MSI (`gh_<ver>_windows_amd64.msi`) directly.
5. **Stopping Already-Running Scheduled Tasks**:
   - `Disable-ScheduledTask` prevents future triggers but does not terminate already-running instances (e.g., `Microsoft_MKC_Logon_Task_ipoint.exe` / `itype.exe`). Follow with `Stop-ScheduledTask` and `Stop-Process` when `State` remains `Running`.
6. **Packaged Service `StartType` & Hanging `Stop-Service`**:
   - Packaged `WindowsApps` services (e.g., `IntelGraphicsSoftwareService`) can ignore `Set-Service -StartupType Manual`; write `Start = 3` (`DWORD`) directly under `HKLM:\SYSTEM\CurrentControlSet\Services\<Name>` (takes effect on next boot/SCM reload).
   - `Stop-Service` can hang on vendor display helpers (e.g., `igfxCUIService2.0.0.0`); prefer `sc.exe stop <Name>` with a short wait so automation does not block.

---

