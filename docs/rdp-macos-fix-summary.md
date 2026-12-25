# Windows RDP Fix Summary for macOS Windows App (0x200d / 0x80004005)

## Problem
macOS Windows App (v11.4.6) repeatedly disconnected from a Windows Pro host over a 2.5GbE LAN with error `0x200d` (on both UDP and TCP), preceded by weird color corruption.

Client log error:
```text
AVC decompress failed! HRESULT: 0x80004005 (DecodeToSurfaceTexture2D) on avc1 (HW)
```

## Root Cause
Group Policy had H.264/AVC hardware encoding and AVC444 chroma mode forced on (`AVCHardwareEncodePreferred = 1`, `AVC444ModePreferred = 1`), triggering a hardware AVC decoder crash on the macOS client.

## Changes Applied (Before -> After)

| Setting / Registry Path | Before | After | Why |
| --- | --- | --- | --- |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services` -> `AVCHardwareEncodePreferred` | `1` | `0` | Disables crashing H.264/AVC HW encode |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services` -> `AVC444ModePreferred` | `1` | `0` | Disables AVC444 mode behind `0x80004005` & color corruption |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services` -> `bEnumerateHWBeforeSW` | `1` | `0` (optional) | Keep `1` for WDDM HW graphics; use `0` only on laptops/headless rigs where you want RDP `dwm.exe` off the dGPU for quiet fans |
| `HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations` -> `DWMFRAMEINTERVAL` | `15` | `15` | ~60 fps DWM frame pacing |
| `HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp` -> `AllowFontAntiAliasing` | (unset) | `1` | Explicitly enables ClearType / font smoothing over RDP |
| `HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp` -> `ColorDepth` / `SelectNetworkDetect` / `SelectTransport` / `UserAuthentication` | `5` / `1` / `2` / `1` | (kept) | 32-bit color, auto network detect, UDP+TCP enabled, NLA on |
| Power Plan (`Balanced`) -> AC USB selective suspend | `Enabled (1)` | `Disabled (0)` | Prevents USB 2.5GbE NIC idle-suspend drops on AC |
| NIC `Ethernet` -> `AllowComputerToTurnOffDevice` / `PnPCapabilities` | `Disabled` / (unset) | `Disabled` / `24` (`0x18`) | Persists NIC power-management disable (note: WMI may still show `SelectiveSuspend: Enabled` until next reboot/link bounce) |
| Firewall / Network Profile | `Private` | (kept) | `RemoteDesktop-UserMode-In-TCP` & `UDP` on `Private` only; Shadow disabled |

Also verify on USB 2.5GbE NICs that Energy-Efficient Ethernet, Green Ethernet, Idle Power Saving, Adaptive Link Speed, and Gigabit Lite are **Disabled**.

## Reusable PowerShell Script (Run as Admin)

```powershell
$tsPol = "HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services"
$ws    = "HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations"
$rdp   = "$ws\RDP-Tcp"

# Stop macOS Windows App 0x200d / DecodeToSurfaceTexture2D 0x80004005 drops
Set-ItemProperty -Path $tsPol -Name "AVCHardwareEncodePreferred" -Type DWord -Value 0
Set-ItemProperty -Path $tsPol -Name "AVC444ModePreferred"        -Type DWord -Value 0

# Keep bEnumerateHWBeforeSW = 1 for WDDM HW graphics (use 0 only to keep a laptop dGPU idle/quiet)
Set-ItemProperty -Path $tsPol -Name "bEnumerateHWBeforeSW"       -Type DWord -Value 1

# 60 fps DWM frame pacing & ClearType over RDP
Set-ItemProperty -Path $ws    -Name "DWMFRAMEINTERVAL"           -Type DWord -Value 15
Set-ItemProperty -Path $rdp   -Name "AllowFontAntiAliasing"      -Type DWord -Value 1

# Optional for USB NICs: disable AC USB selective suspend
powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0
powercfg /setactive SCHEME_CURRENT

gpupdate /force
```

## Note on Post-Change Reboot & Typing Lag
- Reboot after applying so graphics policies (`bEnumerateHWBeforeSW`) and NIC `PnPCapabilities = 24` take full effect (otherwise `dwm.exe` / `WindowsTerminal.exe` can stay bound to a laptop dGPU even after changing the policy).
- On a wired 2.5GbE LAN, round-trip latency should be `0 ms` with no noticeable terminal typing lag.
- If a laptop still feels sluggish with `bEnumerateHWBeforeSW = 0`, test pinning `WindowsTerminal.exe` to Power Saving (iGPU) or compare against `bEnumerateHWBeforeSW = 1` after a clean reboot.
