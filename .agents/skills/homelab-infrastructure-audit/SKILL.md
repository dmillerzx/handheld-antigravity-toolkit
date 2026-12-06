---
name: homelab-infrastructure-audit
description: Non-invasive, read-only network and storage auditing runbook for UniFi Cloud Gateways and Synology DSM 7 NAS devices. Covers UniFi JSON telemetry extraction, RF/VLAN security profiling, Synology DSM WebAPI CSRF SynoToken handling, and Btrfs container inspection.
---

# Homelab Infrastructure Audit Runbook

On-demand entrypoint for non-invasive, read-only audits of UniFi gateways and Synology DSM 7 NAS appliances.

## Core Invariants
- **Strict Read-Only Boundary (Law 23)**: Never modify firewall rules, Wi-Fi parameters, storage pools, or containers during an audit.
- **Synology CSRF Protocol**: DSM 7 WebAPI calls require `SynoToken` in both the `X-SYNO-TOKEN` header and query string.

## Progressive Reference
- **UniFi API Endpoints, Audit Checklist & Synology DSM 7 WebAPI**: [references/unifi-and-synology-endpoints.md](references/unifi-and-synology-endpoints.md)
