$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutDir = Join-Path $RepoRoot "docs\review"
if (-not (Test-Path $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}
$OutFile = Join-Path $OutDir "agy_health_latest.txt"

$Header = "Run Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')`r`n"
Push-Location $RepoRoot
try {
    $Report = & python (Join-Path $RepoRoot "scripts\check_agy_health.py") 2>&1 | Out-String
    Set-Content -Path $OutFile -Value ($Header + $Report) -Encoding UTF8
} finally {
    Pop-Location
}
