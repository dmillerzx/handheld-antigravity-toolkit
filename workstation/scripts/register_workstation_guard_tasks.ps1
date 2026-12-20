# Register Workstation Guard & Weekly Maintenance Scheduled Tasks

$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 1. WorkstationTuning_Guard (Startup + every 4 hours)
$guardTask   = "WorkstationTuning_Guard"
$guardScript = Join-Path $PSScriptRoot "guard_workstation_state.ps1"
$guardAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$guardScript`""
$triggerBoot = New-ScheduledTaskTrigger -AtStartup
$triggerRep  = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Hours 4)

Register-ScheduledTask -TaskName $guardTask -Action $guardAction -Trigger @($triggerBoot, $triggerRep) -Principal $principal -Settings $settings -Force | Out-Null

# 2. WorkstationTuning_WeeklyMaintenance (Sundays at 03:00)
$maintTask   = "WorkstationTuning_WeeklyMaintenance"
$maintScript = Join-Path $PSScriptRoot "weekly_maintenance.ps1"
$maintAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$maintScript`""
$triggerWeek = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 3:00AM

Register-ScheduledTask -TaskName $maintTask -Action $maintAction -Trigger $triggerWeek -Principal $principal -Settings $settings -Force | Out-Null

Write-Host "[OK] Registered '$guardTask' (Startup + every 4h) and '$maintTask' (Sundays 03:00)."
