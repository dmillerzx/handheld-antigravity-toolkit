# UniFi & Synology DSM 7 Audit Endpoints

## 1. Governance & Safety Invariant (Law 23)

- **Strict Read-Only Boundary**: Never modify firewall rules, Wi-Fi parameters, storage pools, or containers during an audit.
- **Surface Critical Exposures**: Quantify risks around UPnP exposure, flat-network consumer IoT broadcast domains, unencrypted DNS, and missing snapshot immutability.
- **Client Risk Profiling**: Categorize every connected endpoint (Core Compute, Media, Smart Appliances, Security/Surveillance) to isolate lateral traversal vectors.

---

## 2. UniFi Gateway Auditing via API/Web (`https://<gateway_ip>`)

### Key Endpoints
- `/proxy/network/api/s/default/rest/wlanconf`:
  - Inspect Wi-Fi SSIDs, frequency bands (5GHz vs 2.4GHz), and WPA security (`wpa_mode`, `wpa3_transition`, `pmf_mode`).
  - Verify RF optimizations: 802.11r Fast Roaming (`fast_roaming_enabled: true`), 802.11v BSS Transition (`bss_transition: true`), multicast enhancement (`mcastenhance_enabled: true`), minimum data rates (`minrate_na_data_rate_kbps`), and DTIM periods (`dtim_na: 3`, `dtim_ng: 1`).
- `/proxy/network/api/s/default/rest/networkconf`:
  - Inspect LAN subnets and VLAN tags (`vlan_enabled`).
  - Verify UPnP state (`upnp_lan_enabled`): If `true`, flag as high-risk in mixed environments.
  - Verify WAN DNS servers (`wan_dns1`, `wan_dns2`) and IPv6 routing state (`wan_type_v6`).
- `/proxy/network/api/s/default/stat/sta`:
  - Extract complete active client table, MAC fingerprints, hostnames, and IP assignments.

### Audit Checklist & Recommendations
1. **UPnP Status**: Toggle UPnP off to prevent smart appliances/IoT from opening dynamic inbound WAN pinholes.
2. **VLAN Segmentation**: Move consumer IoT onto a dedicated VLAN (e.g. VLAN 20) with Inter-VLAN rules blocking IoT-to-LAN initiated connections.
3. **DNS Shield**: Enable DNS-over-HTTPS (DoH) via Cloudflare or Quad9 with automatic DNSSEC validation.
4. **IPv6 WAN**: If the ISP advertises IPv6, enable DHCPv6-PD (/56) and SLAAC on the LAN.

---

## 3. Synology DSM 7 WebAPI Auditing (`https://<nas_ip>:5001`)

Synology DSM 7 mandates CSRF protection for all WebAPI interactions (`{"error":{"code":119},"success":false}` if missing `SynoToken`).

### CSRF SynoToken Protocol
1. **Extract Token**:
   ```javascript
   const token = window.synoToken || (window.SYNO && window.SYNO.SDS && window.SYNO.SDS.Session ? window.SYNO.SDS.Session.SynoToken : null);
   ```
2. **Pass Token** (header + query parameter):
   ```javascript
   fetch(`/webapi/entry.cgi?api=<API>&version=1&method=<METHOD>&SynoToken=${token}`, {
     headers: { 'X-SYNO-TOKEN': token }
   });
   ```
3. **POST Format**: APIs specifying `"requestFormat": "JSON"` in `SYNO.API.Info` require HTTP POST with `Content-Type: application/x-www-form-urlencoded` or JSON payload.

### Core Audit Endpoints
- **`SYNO.Core.System` (method `info`)**: Model, CPU cores/frequency, RAM size, DSM firmware version/update level, system temperature, uptime.
- **`SYNO.Storage.CGI.Storage` (method `load_info`)**: RAID/SHR type, disk temperatures, S.M.A.R.T. health, volumes (usable/used, Btrfs), data scrubbing schedule (`schedule_done`).
- **`SYNO.Docker.Container` (method `list`, POST JSON)**: Container Manager containers, active images, health/uptime, port bindings, bridge network configuration.
- **`SYNO.Core.Share` (method `list`)**: Shared folder mappings and storage volume tiering (e.g. NVMe flash pool for `/docker` vs HDD array for `/Media` and `/Backups`).
- **`SYNO.Core.Security.AutoBlock` (method `get`)**: Verify IP auto-blocking threshold (e.g., 10 failed login attempts).
- **Ransomware Defense**: Verify critical backup shares utilize immutable Btrfs snapshots (WORM retention) via Snapshot Replication.
