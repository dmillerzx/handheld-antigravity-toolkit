# Workstation Guard — Enforces non-reverting runtime invariants
# Intended to run silently as SYSTEM at startup and every 4 hours.

$ErrorActionPreference = "SilentlyContinue"

# 1. Dell Telemetry Services (preserve DPMService; skip stopping DCMS while Dell Command Update is active)
$dcuActive = Get-Process -Name DellCommandUpdate, dcu-cli -ErrorAction SilentlyContinue
foreach ($svcName in @("DellTechHub", "DellClientManagementService")) {
    $svc = Get-Service -Name $svcName
    if ($svc) {
        if ($svc.StartType -ne 'Manual') {
            Set-Service -Name $svcName -StartupType Manual
        }
        if ($svc.Status -eq 'Running' -and -not ($svcName -eq 'DellClientManagementService' -and $dcuActive)) {
            Stop-Service -Name $svcName -Force
        }
    }
}

Get-Process | Where-Object {
    $_.ProcessName -like "Dell.TechHub*" -or
    $_.ProcessName -eq "Dell.CoreServices.Client" -or
    $_.ProcessName -eq "Dell.UCA.Manager"
} | Stop-Process -Force

# 2. Gaming Services (Manual; packaged service reinstalls as Auto if Disabled/killed) & Xbox COM Suppression
foreach ($reg in @(
    "HKLM:\SYSTEM\CurrentControlSet\Services\GamingServices",
    "HKLM:\SYSTEM\CurrentControlSet\Services\GamingServicesNet"
)) {
    if (Test-Path $reg) {
        Set-ItemProperty -Path $reg -Name "Start" -Value 3 -Type DWord -Force
    }
}

Stop-Process -Name XboxPcAppFT -Force

foreach ($x in @("GamingServicesNet", "GamingServices", "XboxService", "XblAuthManager", "XblGameSave", "XboxNetApiSvc")) {
    $svc = Get-Service -Name $x
    if ($svc) {
        if ($svc.StartType -ne 'Manual') {
            Set-Service -Name $x -StartupType Manual
        }
        if ($svc.Status -eq 'Running') {
            Stop-Service -Name $x -Force
        }
    }
}

$xblTask = Get-ScheduledTask -TaskPath "\Microsoft\XblGameSave\" -TaskName "XblGameSaveTask"
if ($xblTask -and $xblTask.State -ne 'Disabled') {
    Disable-ScheduledTask -TaskPath "\Microsoft\XblGameSave\" -TaskName "XblGameSaveTask" | Out-Null
}

# 3. Windows Update No-Auto-Reboot Policy Guard
$auPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
if (-not (Test-Path $auPath)) { New-Item -Path $auPath -Force | Out-Null }
Set-ItemProperty -Path $auPath -Name "NoAutoUpdate" -Value 0 -Type DWord -Force
Set-ItemProperty -Path $auPath -Name "AUOptions" -Value 3 -Type DWord -Force
Set-ItemProperty -Path $auPath -Name "NoAutoRebootWithLoggedOnUsers" -Value 1 -Type DWord -Force
Set-ItemProperty -Path $auPath -Name "AlwaysAutoRebootAtScheduledTime" -Value 0 -Type DWord -Force

$uxPath = "HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings"
if (Test-Path $uxPath) {
    Set-ItemProperty -Path $uxPath -Name "RestartNotificationsAllowed2" -Value 1 -Type DWord -Force
}

# 4. Custom Power Profile & Wake Timer Guard (Balanced scheme)
& powercfg.exe /SETACTIVE 381b4222-f694-41f0-9685-ff5bb260df2e | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP STANDBYIDLE 0 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_SLEEP STANDBYIDLE 600 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP HIBERNATEIDLE 0 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_VIDEO VIDEOIDLE 1200 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_VIDEO VIDEOIDLE 300 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 0 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_SLEEP RTCWAKE 0 | Out-Null

# Processor Power Management (vertical-stand headless quiet-performance tuning, updated 2026-12-27)
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCTHRESHOLD 45 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCTHRESHOLD 70 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFDECTHRESHOLD 40 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFDECTHRESHOLD 40 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFEPP 30 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFEPP 70 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCPOL 0 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCPOL 0 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCFREQMAX 4200 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCFREQMAX 2800 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 5 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 1 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR SYSCOOLPOL 0 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR SYSCOOLPOL 0 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCTIME 1 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFINCTIME 2 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX 100 | Out-Null
& powercfg.exe /SETACVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 3 | Out-Null
& powercfg.exe /SETDCVALUEINDEX SCHEME_CURRENT SUB_PROCESSOR PERFBOOSTMODE 3 | Out-Null

& powercfg.exe /SETACTIVE SCHEME_CURRENT | Out-Null

$userProfile = Get-ChildItem (Join-Path $env:SystemDrive 'Users') -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'Desktop\Scripts_and_Tools') } | Select-Object -First 1 -ExpandProperty FullName

# 5. Intel DPST Guard (keep Display Power Saving Technology disabled)
$dpstScript = if ($userProfile) { Join-Path $userProfile 'Desktop\Scripts_and_Tools\dpst-control-1.0\dpst-control.ps1' } else { $null }
if ($dpstScript -and (Test-Path $dpstScript)) {
    & $dpstScript | Out-Null
    if ($LASTEXITCODE -eq 1) {
        Push-Location (Split-Path $dpstScript)
        & $dpstScript -Disable | Out-Null
        Pop-Location
    }
}

# 6. Windows Telemetry Policy Guard
$dcPolicy = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\DataCollection"
if (-not (Test-Path $dcPolicy)) { New-Item -Path $dcPolicy -Force | Out-Null }
Set-ItemProperty -Path $dcPolicy -Name "AllowTelemetry" -Value 0 -Type DWord -Force

foreach ($telTask in @(
    @{ Path = '\Microsoft\Windows\Customer Experience Improvement Program\'; Name = 'Consolidator' },
    @{ Path = '\Microsoft\Windows\Customer Experience Improvement Program\'; Name = 'UsbCeip' },
    @{ Path = '\Microsoft\Windows\Application Experience\'; Name = 'MareBackup' },
    @{ Path = '\Microsoft\Windows\Application Experience\'; Name = 'Microsoft Compatibility Appraiser Exp' },
    @{ Path = '\Microsoft\Windows\Application Experience\'; Name = 'StartupAppTask' },
    @{ Path = '\Microsoft\Windows\Feedback\Siuf\'; Name = 'DmClient' },
    @{ Path = '\Microsoft\Windows\Feedback\Siuf\'; Name = 'DmClientOnScenarioDownload' }
)) {
    $tObj = Get-ScheduledTask -TaskPath $telTask.Path -TaskName $telTask.Name -ErrorAction SilentlyContinue
    if ($tObj -and $tObj.State -ne 'Disabled') {
        Disable-ScheduledTask -TaskPath $telTask.Path -TaskName $telTask.Name -ErrorAction SilentlyContinue | Out-Null
    }
}

# 7. Logi Options+ Agent Spin Guard (kill runaway agent and restart service if averaging >15% of a core after >10m uptime)
foreach ($logiAgent in @(Get-Process -Name "logioptionsplus_agent")) {
    if ($logiAgent.StartTime) {
        $uptimeSec = ((Get-Date) - $logiAgent.StartTime).TotalSeconds
        if ($uptimeSec -gt 600 -and ($logiAgent.CPU / $uptimeSec) -gt 0.15) {
            Stop-Process -Id $logiAgent.Id -Force
            Restart-Service -Name "OptionsPlusUpdaterService" -Force
        }
    }
}

# 8. Peace & OneNote Startup Drift Guard (Equalizer APO runs at driver level; Office C2R re-injects Send to OneNote)
if ($userProfile) {
    $startupDir = Join-Path $userProfile 'AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup'
    $backupDir = Join-Path $userProfile 'AppData\Local\WorkstationTuning\Startup_Backup'
    foreach ($lnkName in @('Peace.lnk', 'Send to OneNote.lnk')) {
        $lnkPath = Join-Path $startupDir $lnkName
        if (Test-Path $lnkPath) {
            if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory -Path $backupDir -Force | Out-Null }
            Move-Item -Path $lnkPath -Destination (Join-Path $backupDir $lnkName) -Force
        }
    }
}

# 9. Headless RDP Policy Guard (no continuous network detect, no unused PnP redirection)
$tsPol = "HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services"
if (-not (Test-Path $tsPol)) { New-Item -Path $tsPol -Force | Out-Null }
Set-ItemProperty -Path $tsPol -Name "SelectNetworkDetect" -Value 3 -Type DWord -Force
Set-ItemProperty -Path $tsPol -Name "fDisablePNPRedir" -Value 1 -Type DWord -Force
Set-ItemProperty -Path $tsPol -Name "AVCHardwareEncodePreferred" -Value 0 -Type DWord -Force
Set-ItemProperty -Path $tsPol -Name "AVC444ModePreferred" -Value 0 -Type DWord -Force
Set-ItemProperty -Path $tsPol -Name "bEnumerateHWBeforeSW" -Value 0 -Type DWord -Force

# Preserve macOS/RDP Remote Audio microphone passthrough across reboots and updates
$rdpTcp = "HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp"
if (Test-Path $rdpTcp) {
    Set-ItemProperty -Path $rdpTcp -Name "fDisableAudioCapture" -Value 0 -Type DWord -Force
}
$micConsent = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
if (Test-Path $micConsent) {
    Set-ItemProperty -Path $micConsent -Name "Value" -Value "Allow" -Type String -Force
}
foreach ($coreAudioSvc in @("AudioEndpointBuilder", "Audiosrv", "TermService")) {
    $caSvc = Get-Service -Name $coreAudioSvc -ErrorAction SilentlyContinue
    if ($caSvc) {
        if ($caSvc.StartType -ne 'Automatic') {
            Set-Service -Name $coreAudioSvc -StartupType Automatic -ErrorAction SilentlyContinue
        }
        if ($caSvc.Status -ne 'Running') {
            Start-Service -Name $coreAudioSvc -ErrorAction SilentlyContinue
        }
    }
}

# Keep NVDisplay.ContainerLocalSystem Manual (does not affect nvlddmkm driver or CUDA/gaming)
$nvSvc = Get-Service -Name "NVDisplay.ContainerLocalSystem"
if ($nvSvc -and $nvSvc.StartType -ne 'Manual') {
    Set-Service -Name "NVDisplay.ContainerLocalSystem" -StartupType Manual
}

# 10. Win 11 Recall Policy Guard (HKLM\...\Policies\Microsoft\Dsh\AllowNewsAndInterests is ACL-protected on 26H2)
$aiPol = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI"
if (-not (Test-Path $aiPol)) { New-Item -Path $aiPol -Force | Out-Null }
Set-ItemProperty -Path $aiPol -Name "DisableAIDataAnalysis" -Value 1 -Type DWord -Force

# 11. Headless Workstation Service Guard (2026-12-27)
# Keep unused headless/telemetry/disabled-hardware services at Manual (do not force-stop if user starts on demand).
# Explicitly preserved Auto/active: TermService, sshd, OpenVPNService*, WSLService, WslInstaller, WSearch, SysMain, CoworkVMService, BoxUpdateSvc, LogiSyncStub.
foreach ($hSvcName in @(
    'SessionSvc', 'WbioSrvc', 'StiSvc', 'TISmartAmpService', 'cplspcon',
    'IntelAudioService', 'NVWMI', 'WSAIFabricSvc', 'whesvc',
    'WMIRegistrationService', 'jhi_service', 'igfxCUIService2.0.0.0',
    'TrkWks', 'GameInputRedistService'
)) {
    $hSvc = Get-Service -Name $hSvcName -ErrorAction SilentlyContinue
    if ($hSvc -and $hSvc.StartType -ne 'Manual') {
        Set-Service -Name $hSvcName -StartupType Manual -ErrorAction SilentlyContinue
    }
}
$igsReg = 'HKLM:\SYSTEM\CurrentControlSet\Services\IntelGraphicsSoftwareService'
if (Test-Path $igsReg) {
    Set-ItemProperty -Path $igsReg -Name 'Start' -Value 3 -Type DWord -Force -ErrorAction SilentlyContinue
}

