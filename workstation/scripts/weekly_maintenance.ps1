# Weekly Workstation Maintenance — Temp pruning (>7 days) & DISM cleanup
# Intended to run silently as SYSTEM weekly (Sundays 3:00 AM).

$ErrorActionPreference = "SilentlyContinue"

# 1. Prune stale temp files (> 7 days)
$cutoff = (Get-Date).AddDays(-7)
$tempDirs = @(
    "$env:SystemRoot\Temp",
    "$env:LOCALAPPDATA\Temp"
)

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
