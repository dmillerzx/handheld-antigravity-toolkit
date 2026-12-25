# Weekly Workstation Maintenance — Temp pruning (>7 days) & DISM cleanup
# Intended to run silently as SYSTEM weekly (Sundays 3:00 AM).

$ErrorActionPreference = "SilentlyContinue"

# 1. Prune stale temp files (> 7 days) across system and user profiles
$cutoff = (Get-Date).AddDays(-7)
$tempDirs = @("$env:SystemRoot\Temp")
$usersRoot = Join-Path $env:SystemDrive 'Users'
if (Test-Path $usersRoot) {
    Get-ChildItem -Path $usersRoot -Directory | ForEach-Object {
        $uTemp = Join-Path $_.FullName 'AppData\Local\Temp'
        if (Test-Path $uTemp) { $tempDirs += $uTemp }
    }
}
if ($env:LOCALAPPDATA) {
    $selfTemp = Join-Path $env:LOCALAPPDATA 'Temp'
    if ((Test-Path $selfTemp) -and ($tempDirs -notcontains $selfTemp)) { $tempDirs += $selfTemp }
}

foreach ($dir in $tempDirs) {
    if (Test-Path $dir) {
        Get-ChildItem -Path $dir -Recurse -File |
            Where-Object { $_.LastWriteTime -lt $cutoff } |
            Remove-Item -Force
        Get-ChildItem -Path $dir -Recurse -Directory |
            Sort-Object { $_.FullName.Length } -Descending |
            Where-Object { -not (Get-ChildItem -Path $_.FullName -Force) } |
            Remove-Item -Force
    }
}

# 2. DISM Component Store Cleanup (only if no reboot is pending)
$rebootPending = (Test-Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired") -or
                 (Test-Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending")

if (-not $rebootPending) {
    & dism.exe /Online /Cleanup-Image /StartComponentCleanup | Out-Null
}
