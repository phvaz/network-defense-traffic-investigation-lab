# Indicators of Compromise — Incident on `DESKTOP-2F965T3`, 2026-12-03

Lab-only indicators. `192.168.56.0/24` is a VirtualBox host-only network and `.example` is a reserved domain (RFC 2606): none of these values exist on the internet.

## Network

| Type | Value | Context | Confidence |
|---|---|---|---|
| Domain | `update-cdn.example` | HTTP `Host` header of all 14 requests; **never resolved over DNS on the wire** | High |
| IP:port | `192.168.56.102:8080` | Attacker server ("external infrastructure" in the scenario) | High |
| URL | `http://update-cdn.example:8080/static/update.ps1` | Delivery of the script | High |
| URL | `http://update-cdn.example:8080/api/v1/ping?id=<COMPUTERNAME>` | Check-in (beacon); leaks the victim hostname | High |
| URL | `http://update-cdn.example:8080/api/v1/sync` (POST) | Exfiltration endpoint | High |
| User-Agent | `Mozilla/5.0 (Windows NT; Windows NT 10.0; pt-BR) WindowsPowerShell/5.1.19041.7844` | All 14 requests: PowerShell 5.1's built-in web client | Medium (legitimate admin scripts use it too) |
| HTTP header | `Server: nginx` | Self-declared by the attacker server; **not** a reliable identifier | Low |
| Behaviour | 12 GET requests, 10–14 s apart, identical 6-byte reply `sleep` | Beacon with jitter | High |
| Behaviour | POST of ~143 kB with ~94:1 out/in byte ratio | Exfiltration shape | High |
| Behaviour | TCP SYN, window **1024**, TTL 37–59, from a host whose normal TTL is 128 | Nmap raw SYN scan | High |
| Behaviour | ~2 ARP requests per address across a whole /24 within 4 s | Host discovery sweep | High |

## Files (SHA-256)

| File | Size | SHA-256 | Where seen |
|---|---|---|---|
| `update.ps1` | 114 B | `e710f30716eff861a579d4ee61ea1fdedbe6daecefb1a8485989dfb22253b695` | Downloaded; rebuilt from PCAP; server log |
| `clientes-export.csv` (exfiltrated) | 143,393 B | `24164f9291798f00762d1f3fdaf1e356e871149a6d59582af74a5c5f03a9647d` | Victim before upload; rebuilt from PCAP; server after upload |
| Beacon reply body (`sleep\n`) | 6 B | `9fee736a97a043c3988e5ea2dbb9f8b0e4dbdbbf135ba7ba61ea0bdc0b53cbad` | Rebuilt from PCAP, 12 times |

## Host

| Type | Value | Context |
|---|---|---|
| Affected host | `192.168.56.101`, hostname `DESKTOP-2F965T3` | Hostname read from the beacon URL |
| Path (ground truth, not network-observable) | `%TEMP%\update.ps1` | Where the script was saved |
| Path (ground truth, not network-observable) | `%USERPROFILE%\Documents\clientes-export.csv` | Source of the exfiltrated file |
| Hosts-file entry (ground truth) | `192.168.56.102 update-cdn.example` | Explains the absence of DNS |

## Detection rules that fired

| sid | Rule | Alerts |
|---|---|---|
| 9000001 | LAB22 PowerShell User-Agent | 14 |
| 9000002 | LAB22 Possible beacon: 5 HTTP requests in 60 s | 2 |
| 9000003 | LAB22 Nmap raw SYN window 1024 | 1 |

Rules: [`lab22.rules`](../../module05-network-defense/lab22-writing-detection-rules/lab22.rules).
