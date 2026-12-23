# Final Report — Network Investigation of Workstation `DESKTOP-2F965T3`

| | |
|---|---|
| **Case** | Module 06 simulated incident (staged in [LAB 24](../lab24-staging-the-incident/), investigated in [LAB 25](../lab25-investigating-from-the-alert/)) |
| **Incident date** | 2026-12-03, 17:45–18:04 UTC |
| **Report date** | 2026-12-03 |
| **Revision** | 2026-12-23: chain of custody annex added (§12). Findings and conclusions unchanged |
| **Classification** | Lab exercise. All addresses, domains and data are synthetic |
| **Companion files** | [`timeline.md`](timeline.md) · [`iocs.md`](iocs.md) · [chain of custody annex](chain-of-custody/README.md) |

---

## 1. Executive Summary

On 2026-12-03 the workstation `DESKTOP-2F965T3` (`192.168.56.101`) communicated for about 18 minutes with a server presenting itself as `update-cdn.example` (`192.168.56.102:8080`). The network evidence is consistent with a **compromise in four stages**:

1. **Delivery (17:45 UTC):** the workstation downloaded a PowerShell script.
2. **Command-and-control (17:52–17:55):** it then checked in with the same server 12 times at irregular 10–14 s intervals, sending its own hostname each time.
3. **Internal reconnaissance (17:55):** it swept its whole subnet and probed 100 common ports on the server, with traffic matching Nmap.
4. **Exfiltration (18:03):** it uploaded a 143,393-byte file to the server. The file was **rebuilt from the network capture**; it is a list of 3,000 customer records, and its SHA-256 matches the file hashed on the workstation before sending and on the server after receiving.

Customer data **left the workstation**. The investigation found no evidence of other affected hosts, but the sensor could only see traffic to or from itself, so this is **not** evidence that none exist.

**Priority actions:** isolate `DESKTOP-2F965T3`, block `update-cdn.example` / `192.168.56.102:8080`, collect host evidence (PowerShell logs, temporary folders, the `hosts` file) before reimaging, and treat the customer list as disclosed.

---

## 2. Investigation Scope

| In scope | Out of scope |
|---|---|
| Network traffic to and from `192.168.56.101` on the lab segment, 17:44–18:05 UTC | Host forensics (memory, disk, event logs) on the workstation |
| Suricata alerts from three custom rules | Other detection rule sets (ET Open was not loaded during capture) |
| Rebuilding transferred files from the capture | Malware reverse engineering (the script was 114 bytes and printed one line) |
| Grading conclusions against the staging notes | Attribution of the operator |

**Question to answer:** *Did the workstation communicate with unknown infrastructure, and did data leave it?* Answer: **yes, and yes** (§5).

---

## 3. Network Architecture

| Element | Address | Role in this case |
|---|---|---|
| Workstation `DESKTOP-2F965T3` | `192.168.56.101` (Windows 10, VirtualBox MAC `08:00:27:46:67:11`) | Affected host |
| Server `update-cdn.example` | `192.168.56.102:8080` (MAC `08:00:27:c3:37:eb`) | Remote server receiving check-ins and data; stands for external infrastructure |
| Sensor | Same machine as the server, interface `eth1` | `tcpdump` full capture + Suricata 8.0.8 live |
| VirtualBox DHCP | `192.168.56.100` | Found by the scan; not involved |
| Physical host | `192.168.56.1` | Excluded from capture by filter |

Segment: `192.168.56.0/24` host-only network, no router, no DNS server observed. Sensor filter: `host 192.168.56.101 and not host 192.168.56.1`.

**Caveat:** the sensor and the remote server are the same machine. The sensor therefore saw every packet between the two, but only broadcasts (ARP) of the workstation's traffic toward any other host.

---

## 4. Evidence Collected

| Item | Description | SHA-256 | Integrity |
|---|---|---|---|
| `lab24-incident.pcap` (EVD-001) | 989 frames, 221,492 bytes, 17:45:17.755 → 18:03:44.237 | `d789b88879e77d8ba34b174c8b24694fc94929771a1e9f5d6b8e5c8099af03cb` | Hashed after `tcpdump` exited; re-verified after transfer (`sha256sum -c`: OK). 0 packets dropped by kernel |
| `lab24-fast.log` (EVD-002) | 17 Suricata alerts | `78934110d1d994659671980c17fc7795e4032b8bd185547f3701bc22a2e3d946` | Suricata reported 989 packets, 0 drops: same count as `tcpdump` |
| `lab24-eve-no-stats.json` (EVD-004) | 160 events: 17 alert, 114 flow, 14 http, 15 fileinfo | `83e36bd433c7cce2cad11c35b960f5ced389ec7d8361963e64eeb6d3f207c82c` | Derived from `eve.json` by removing periodic `stats` events only |
| Rebuilt `update.ps1` (EVD-005) | 114 B, from HTTP Export Objects | `e710f307…b695` | Matches server log |
| Rebuilt POST body (EVD-006) | 143,393 B, from HTTP Export Objects | `24164f92…647d` | Matches source and destination hashes |

Published in [`lab25-investigating-from-the-alert/evidence/`](../lab25-investigating-from-the-alert/evidence/). Identifiers, origin and handling of each item: [§12](#12-chain-of-custody).

---

## 5. Technical Findings

**F1 — Script downloaded with PowerShell.** At 17:45:17.757 the workstation requested `GET /static/update.ps1` from `update-cdn.example:8080` with the User-Agent `WindowsPowerShell/5.1.19041.7844` and received a 114-byte script. *Evidence:* PCAP frame 4 onward; alert sid 9000001; rebuilt file hash.

**F2 — Periodic check-ins (beacon).** Twelve `GET /api/v1/ping?id=DESKTOP-2F965T3` requests between 17:52:46 and 17:54:52, spaced 10.2–14.2 s, each answered with the same 6-byte `sleep`. Each conversation is the same size (10 packets: 498 B to the server, 405 B back). *Evidence:* PCAP; 12 × sid 9000001; 2 × sid 9000002 (threshold rule).

**F3 — Hostname disclosed by the beacon.** The `id` parameter carries `DESKTOP-2F965T3`, identifying the workstation independently of its IP address.

**F4 — Subnet discovery and port scan.** 510 ARP requests for 254 addresses in 4.1 s (17:55:53–57), followed by 100 TCP SYNs to the server in 60 ms with window 1024 and TTLs of 37–59. The workstation's own TCP traffic uses TTL 128 and window 64240, which is consistent with probes crafted outside the operating system's TCP stack, as Nmap's raw SYN scan does. Port 8080 answered; the workstation never completed or reset that connection, so the server retransmitted its SYN/ACK five times. *Evidence:* PCAP; 1 × sid 9000003; 100 flows from source port 54716 in `eve.json`.

**F5 — Customer data uploaded.** At 18:03:44 the workstation sent `POST /api/v1/sync` with a 143,393-byte body, answered `200 ok`. The flow (`flow_id 2015679503187622`) moved 149,292 B out and 1,590 B back (≈ 94:1). The body, rebuilt from the PCAP, is a CSV of 3,000 customer records (`id, name, e-mail, value`). *Evidence:* PCAP; `eve.json` flow/http events; rebuilt file whose SHA-256 equals both endpoint hashes.

**F6 — No DNS on the wire.** The capture contains no UDP at all. The domain appears only in HTTP `Host` headers.

---

## 6. Timeline of Events

Condensed; the full version with sources is [`timeline.md`](timeline.md).

| Time (UTC) | Phase | Event |
|---|---|---|
| 17:45:17 | Delivery | `GET /static/update.ps1` (114 B) |
| 17:52:46 → 17:54:52 | C2 | 12 check-ins, 10–14 s apart |
| 17:55:53 → 17:55:57 | Recon | ARP sweep of the /24, then 100 SYN probes to the server |
| 18:03:43 → 18:03:44 | Exfiltration | `POST /api/v1/sync`, 143,393 B of customer data |

---

## 7. Indicators of Compromise

Full list in [`iocs.md`](iocs.md). Key indicators:

- Domain `update-cdn.example`, server `192.168.56.102:8080`
- URLs `/static/update.ps1`, `/api/v1/ping?id=`, `/api/v1/sync`
- User-Agent `WindowsPowerShell/5.1.19041.7844` making requests to that server
- SHA-256 `e710f307…b695` (script), `24164f92…647d` (exfiltrated file)

---

## 8. Analysis and Interpretation

**What the evidence supports (high confidence):**

- One host, `192.168.56.101` / `DESKTOP-2F965T3`, performed all four activities. They share the source IP, the destination, and (for the HTTP stages) the exact User-Agent.
- The 12 check-ins are **periodic with jitter**, not human browsing: identical requests and replies, regular but non-constant spacing.
- The scan traffic is **consistent with** Nmap (window 1024, randomised TTL, 100 probes in 60 ms).
- A specific file of customer records **left the host**, and its identity is fixed by three matching hashes.

**What is inferred (assumptions), and why it stays an assumption:**

| Inference | Why it is plausible | Why the network cannot confirm it | Ground truth |
|---|---|---|---|
| The downloaded script was executed | Activity followed the download | Execution happens on the host, not on the wire | True |
| The script produced the check-ins, the scan and the upload | Same host, same server, same client library | Network data identifies hosts, not processes; a 7.5-min gap separates download and check-ins | **False**: each stage was a separate command |
| The domain was resolved through the `hosts` file | No DNS packet exists | A DNS cache or an uncaptured resolver path would look the same | True |
| The server runs nginx | `Server: nginx` header | The header is self-declared | **False**: it is a Python script |

The two false inferences are the main lesson of this case: the tempting story "one implant did everything" is **consistent with** the network data, but nothing in that data **shows** it. In a real case only host evidence could settle it.

**Side observation (host-side artefact).** During the scan, Nmap on the workstation named `192.168.56.102` as `intranet.acme.lab`. That name never appears on the wire. It comes from an older line in the workstation's `hosts` file (added in LAB 13). This is a host-side artefact, recorded here because it shows the `hosts` file maps the same server under more than one name.

**Mapping to MITRE ATT&CK** (based on observed behaviour, not on a recovered implant):

| Tactic | Technique | Basis |
|---|---|---|
| Command and Control | T1105 Ingress Tool Transfer | F1 |
| Execution | T1059.001 PowerShell | PowerShell User-Agent on all requests (execution itself not observed) |
| Command and Control | T1071.001 Web Protocols | F2: HTTP check-ins |
| Command and Control | T1571 Non-Standard Port | HTTP on 8080 |
| Discovery | T1018 Remote System Discovery | F4: ARP sweep |
| Discovery | T1046 Network Service Discovery | F4: SYN scan |
| Discovery | T1082 System Information Discovery | F3: hostname sent to the server |
| Exfiltration | T1041 Exfiltration Over C2 Channel | F5: same server and protocol as the check-ins |

---

## 9. Limitations

1. **Single vantage point.** The sensor was the remote server itself. Traffic from the workstation to any other host (other than broadcasts) was not visible, so lateral movement cannot be excluded.
2. **No host evidence.** No memory image, disk image, PowerShell log or `hosts` file was collected. Process attribution, persistence and execution remain unknown.
3. **Partial rule coverage.** Only three custom rules ran live. "17 alerts" describes what these rules look for, not everything that happened.
4. **Clock alignment.** All times use the sensor's clock. The workstation's clock ran about 1 s ahead; host-side times in the timeline are corroboration only.
5. **Self-staged scenario.** The incident was staged in LAB 24, so its ground truth was known. Ground truth was used to **grade** the findings after the fact, not to reach them.
6. **Cleartext protocol.** The whole case was readable because it used HTTP. Over HTTPS, F1–F5 would be reduced to sizes, timing and the TLS SNI (see LAB 13).
7. **Custody formalised afterwards.** The chain of custody was documented on 2026-12-23. The hash of the original `eve.json` and some tool versions and times were not recorded; they are listed as gaps (§12).

---

## 10. Recommendations

**Immediate (containment)**

1. Isolate `DESKTOP-2F965T3` from the network.
2. Block `update-cdn.example` and `192.168.56.102:8080` at the egress firewall and DNS layer.
3. Collect host evidence **before** reimaging: memory, PowerShell event logs (4103/4104), temporary folders where downloaded scripts land (e.g. `%TEMP%`), the `hosts` file, and any local copy of the uploaded customer list.

**Short term (eradication and recovery)**

4. Reimage the workstation after collection; reset the credentials used on it.
5. Treat the 3,000 customer records as disclosed and start the data-breach process the organisation's policy requires.
6. Hunt across the network for the IOCs in `iocs.md`, especially the PowerShell User-Agent talking to unusual hosts and ports.

**Longer term (prevention and detection)**

7. Enable PowerShell Script Block Logging and Constrained Language Mode on workstations; alert on `-ExecutionPolicy Bypass`.
8. Keep the three LAB 22 rules and add one for large outbound POSTs from workstations (out/in byte ratio).
9. Monitor and lock down changes to `C:\Windows\System32\drivers\etc\hosts`.
10. Place the network sensor on a span/mirror port, not on a single endpoint, so traffic between workstations is visible.

---

## 11. Technical Reproducibility

Everything above can be reproduced from the published evidence.

```console
# Integrity
cd module06-dfir-investigation/lab25-investigating-from-the-alert/evidence
sha256sum -c SHA256SUMS

# Overview
capinfos lab24-incident.pcap
tshark -r lab24-incident.pcap -q -z io,phs
tshark -r lab24-incident.pcap -q -z conv,tcp

# HTTP requests (F1, F2, F3, F5)
tshark -r lab24-incident.pcap -Y http.request -T fields \
  -e frame.time -e tcp.srcport -e http.request.method -e http.host -e http.request.uri -e http.user_agent

# Scan (F4)
tshark -r lab24-incident.pcap -Y "arp.opcode==1 && arp.src.proto_ipv4==192.168.56.101" | wc -l
tshark -r lab24-incident.pcap -Y "tcp.flags.syn==1 && tcp.flags.ack==0 && tcp.window_size_value==1024" \
  -T fields -e ip.ttl | sort | uniq -c

# Files (F5)
tshark -r lab24-incident.pcap -q --export-objects http,obj
sha256sum obj/update.ps1 obj/sync

# Alert -> flow (F5)
jq -c 'select(.flow_id==2015679503187622) | {event_type, http, flow}' lab24-eve-no-stats.json
```

To regenerate the incident itself, follow [LAB 24](../lab24-staging-the-incident/) with [`site/c2.py`](../lab24-staging-the-incident/site/c2.py) and the LAB 22 rules. Hashes of the generated CSV will differ, since its values are random.

---

## 12. Chain of Custody

The full annex is in [`chain-of-custody/`](chain-of-custody/README.md) and follows the procedure [`POP-DFIR-001`](../../methodology/chain-of-custody/POP-DFIR-001.md). It was prepared on 2026-12-23, after the investigation, and separates records made at the time from those reconstructed later.

- **Verified on 2026-12-23:** the published capture and both Suricata logs match the hashes recorded on 2026-12-03. The script and the customer list were extracted again from the capture with matching hashes.
- **Main gap:** no hash of the original `eve.json` (EVD-003) was recorded before the `stats` events were removed, so EVD-004 cannot be tied to its source by integrity data.
- **Destination copy:** the server computed the hash of the upload but did not store the file. EVD-008 is therefore a record of a hash, not a preserved file.
- **Not verified:** whether the original files still exist on the lab VMs.

These gaps do not change findings F1 to F6. The capture (EVD-001) supports each of them, and its hash was recorded on the day.
