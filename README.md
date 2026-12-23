# Network Defense & Traffic Investigation Lab

**A hands-on lab building network knowledge for security investigation: from how two hosts talk on a LAN, to traffic analysis, reconnaissance, detection, and a simulated DFIR network investigation.**

`VirtualBox · Kali Linux · Windows 10` · `Wireshark · Nmap · Suricata` · `RFC 3227 · ISO/IEC 27037 · NIST SP 800-86 / 800-61` · `Status: Complete — Modules 00–06`

---

## Overview

This project builds and investigates a small corporate network in a controlled lab. The scenario: I have been engaged to assess the infrastructure of a small company that has an administrative network, an employee network, internal servers, a guest network, and an internet connection. The mission is to build that infrastructure, understand how it works, implement security controls, and then investigate suspicious activity on it.

The goal is **not** to become a network administrator. It is to understand networking well enough to **read network traffic, recognise abnormal behaviour, and investigate how an attack develops** inside a corporate environment, with the analyst mindset of DFIR.

Every lab follows the same discipline used in my forensic investigations:

- **Observed fact → technical interpretation → conclusion.** Findings carry exactly the strength the evidence permits ("consistent with", not "proves").
- **Evidence integrity.** Every packet capture is saved and SHA-256 hashed immediately. Every published capture ships with a hash manifest so results can be verified independently (captures that would expose the home network are kept private and only their hashes are published).
- **Troubleshooting is documented, not hidden.** Failures, hypotheses, and how each one was verified are part of the record.
- **Chain of custody.** [`POP-DFIR-001`](methodology/chain-of-custody/POP-DFIR-001.md) defines how evidence is identified, collected, processed and stored. It is applied to [Module 06](module06-dfir-investigation/lab26-timeline-iocs-and-report/chain-of-custody/), with records made at the time kept apart from those reconstructed later.

---

## Roadmap

| Module | Focus | Main tools | Status |
|---|---|---|---|
| [**00 — Lab Environment**](module00-lab-environment/) | VMs, VirtualBox network modes, isolation | VirtualBox | ✅ Complete |
| [**01 — Networking Fundamentals**](module01-networking-fundamentals/) | IPv4, subnetting, MAC, ARP, ICMP, DNS, TCP/UDP, ports | `ip`, `ipconfig`, Wireshark | ✅ Complete |
| [**02 — Network Architecture**](module02-network-architecture/) | VLANs, trunking, inter-VLAN routing, ACLs, DHCP, NAT | Cisco Packet Tracer | ✅ Complete |
| [**03 — Traffic Analysis**](module03-traffic-analysis/) | PCAP analysis, TCP in depth, HTTP, TLS metadata, scan/C2/exfiltration patterns | Wireshark | ✅ Complete |
| [**04 — Network Reconnaissance**](module04-network-reconnaissance/) | Host discovery, port/service/OS detection, exposure mapping | Nmap | ✅ Complete |
| [**05 — Network Defense**](module05-network-defense/) | Firewalling, IDS rules, alert triage, alert ↔ PCAP correlation | nftables, Suricata | ✅ Complete |
| [**06 — DFIR Network Investigation**](module06-dfir-investigation/) | Simulated incident: timeline, IOCs, hypotheses, formal report | All of the above | ✅ Complete |

---

## Target architecture

The corporate network built in Module 02 (Cisco Packet Tracer):

| Segment | VLAN | Hosts |
|---|---|---|
| Administration | 10 | Two admin workstations |
| Employees | 20 | Two workstations |
| Servers | 30 | One server (static address) |
| Guests | 40 | Guest workstation |

With a switch, router-on-a-stick inter-VLAN routing, IPv4 addressing, DHCP, ACLs between segments, and NAT to a simulated ISP. The design is documented in Module 02. Host firewalling and traffic monitoring (IDS) are built later, on the VirtualBox lab, in Module 05.

---

## Completed labs

| Lab | What it demonstrates | Evidence |
|---|---|---|
| [**LAB 01 — Understanding Network Communication**](module01-networking-fundamentals/lab01-network-communication/) | ARP resolution before ICMP; broadcast vs unicast; ARP cache as volatile evidence; cross-source MAC correlation; TTL as an OS indicator; layer-2 troubleshooting with `ip neigh` | `lab01-arp-icmp.pcapng` (SHA-256 verified) |
| [**LAB 02 — DNS Resolution and TCP Connections**](module01-networking-fundamentals/lab02-dns-and-tcp/) | Gateway ARP vs remote destinations; DNS over UDP; TCP handshake, HTTP, FIN vs RST; capture/tool cross-correlation; why a source address is not proof of origin | `lab02-dns-sanitized.pcapng`, `lab02-tcp-sanitized.pcapng` (resolver address redacted, SHA-256 verified) |
| [**LAB 03 — Routing and the Path to the Internet**](module01-networking-fundamentals/lab03-routing-and-traceroute/) | Routing table and default route; traceroute via TTL expiry; how a NAT middlebox hid the real path; double NAT and CGNAT implications for attribution; detecting an incomplete capture | Captures retained privately (home network); SHA-256 recorded |
| [**LAB 04 — Ports and Active Connections**](module01-networking-fundamentals/lab04-ports-and-connections/) | Listening ports on Kali vs Windows; PID → program → service attribution; outbound connections and ephemeral ports; default services as attack surface | Socket-table screenshots |
| [**LAB 05 — VLANs: Segmenting One Switch**](module02-network-architecture/lab05-vlans/) | Switch vs router; one switch split into two VLANs; before/after ping test isolating a single variable; MAC address table as volatile evidence of port and segment | `lab05-vlans.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 06 — Inter-VLAN Routing (Router-on-a-Stick)**](module02-network-architecture/lab06-inter-vlan-routing/) | 802.1Q trunk and router subinterfaces; one subnet and gateway per VLAN; routed path confirmed by ping, tracert and TTL decrement (128 → 127) | `lab06-intervlan.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 07 — ACLs: Filtering Traffic Between VLANs**](module02-network-architecture/lab07-acl/) | Extended ACL blocking one VLAN from another; stateless side effect on replies; ICMP unreachable vs timeout; hit counters (8 matches) reconciled with tests | `lab07-acl.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 08 — Servers and Guests VLANs**](module02-network-architecture/lab08-servers-guests/) | Four-VLAN corporate design complete; guest-to-admin segmentation gap found by testing and closed with a guest ACL; counters reconciled with tests | `lab08-servers-guests.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 09 — DHCP: Automatic Addressing per VLAN**](module02-network-architecture/lab09-dhcp/) | Router-hosted DHCP per VLAN; why the guest ACL let DHCP through; binding table (IP → MAC) cross-checked with the LAB 05 MAC table, exposing and correcting a documentation error | `lab09-dhcp.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 10 — NAT: Sharing One Public Address**](module02-network-architecture/lab10-nat/) | Simulated ISP and internet server; before/after test showing private addresses cannot get replies; NAT overload (PAT); translation table as the volatile record linking a public address back to an internal host | `lab10-nat.pkt` (Packet Tracer project, SHA-256 verified) |
| [**LAB 11 — TCP in Depth: Handshakes, Retransmissions and Capture Integrity**](module03-traffic-analysis/lab11-tcp-in-depth/) | One click, two connections (favicon); cached 304; idle pre-connections with keep-alives; 10 % induced loss read as duplicate ACKs and 80 fast retransmissions; capture-point artefacts (unseen drops, TSO); a hash taken before `tcpdump` finished writing, caught and corrected | `lab11-tcp.pcap` (SHA-256 verified) |
| [**LAB 12 — HTTP: Reading Streams and Extracting Files**](module03-traffic-analysis/lab12-http-streams-and-objects/) | Cleartext login and session cookie recovered with Follow TCP Stream; `clientes.csv` rebuilt with Export Objects, byte-identical to the original (SHA-256); navigation path from Referer; client profile from headers, with its limits | `lab12-http.pcap` (SHA-256 verified) |
| [**LAB 13 — TLS: What Encryption Hides and What Still Leaks**](module03-traffic-analysis/lab13-tls-metadata/) | Same login as LAB 12 over HTTPS: SNI, timing, volume and JA4 visible without keys; credentials, cookie and file recovered only with the browser key log (file hash-matched); 15 encrypted `Certificate Unknown` alerts read after decryption; key log filtered to the capture before publishing | `lab13-tls.pcap` + filtered key log (SHA-256 verified) |
| [**LAB 14 — Suspicious Patterns: Scan, Beaconing and Exfiltration**](module03-traffic-analysis/lab14-suspicious-patterns/) | Three attack behaviours read from traffic shape alone: SYN scan silently dropped by the firewall, PowerShell beacon to a fake C2 every 10.2 s, 5 MiB one-way upload hash-matched on both ends; capture gaps recognised as a capture-side limit | `lab14-suspeito.pcap` (SHA-256 verified) |
| [**LAB 15 — Investigation Challenge: The ACME Incident**](module03-traffic-analysis/lab15-investigation-challenge/) | Worked example on a synthetic capture: patient zero, delivery, jittered C2 beacon vs a benign periodic updater, scan and collection on C2 command, exfiltrated file hash-matched to its source; timeline, IOCs, ATT&CK mapping | `lab15-acme-incident.pcap` + generator script (SHA-256 verified, reproducible) |
| [**LAB 16 — Host Discovery: ARP vs Ping**](module04-network-reconnaissance/lab16-host-discovery/) | Same /24 swept with ARP (4 hosts, 2.5 s) and ping only (2–3 hosts, ~40 s); a host firewall hides from ping but not from ARP; a forgotten manual `ICMPv4-In` rule found on the Windows VM and disabled; "no reply" read as filtered, not absent | Scanner output screenshots |
| [**LAB 17 — Port Scanning: Open, Closed, Filtered, and SYN vs Connect**](module04-network-reconnaissance/lab17-port-scanning/) | Default firewall: 1000/1000 filtered; narrowly scoped rules produce `open` on 445 while an empty allowed port stays `filtered` (Windows stealth) but shows `closed` on Linux; SYN vs connect scan on the wire (3 vs 4 packets) and the `win 1024` raw-SYN fingerprint | Scanner and `tcpdump` screenshots |
| [**LAB 18 — Service and OS Detection: Reading the Badge, and Faking It**](module04-network-reconnaissance/lab18-service-and-os-detection/) | Windows OS identified only as a family ("JUST GUESSING", 7 candidates) because stealth mode left no closed port; OpenSSH/Apache versions read straight from banners; a one-line `ncat` fake banner makes Nmap report OpenSSH 7.4 | Scanner screenshots |
| [**LAB 19 — NSE Scripts and the Lab's Exposure Map**](module04-network-reconnaissance/lab19-nse-and-exposure-map/) | SMB queried without credentials (no SMBv1, signing optional, clock readable); full 65,535-port scans find a default-allowed port (7680) missed by top-1000 scans; exposure map with origin and decision; lab exceptions removed and verified | Scanner and `ss` screenshots |
| [**LAB 20 — Host Firewall with nftables: Default Deny, State, and Logging**](module05-network-defense/lab20-host-firewall-nftables/) | Roles flipped (Windows scans, Kali defends); default deny turns open/closed into filtered; a stateless ruleset kills outbound replies (100 % ping loss) until `ct state` is added; drop log shows 4 SYNs / 176 bytes with Nmap's `WINDOW=1024` and randomised TTLs | Firewall, log and scanner screenshots |
| [**LAB 21 — Suricata: First Alerts**](module05-network-defense/lab21-suricata-first-alerts/) | ET Open (53,609 rules enabled); DHCP hostname alert from the sensor itself; Nmap scan missed twice (sid 2009582 disabled, then `$EXTERNAL_NET` excluded the internal attacker); after the fix, 1 thresholded alert for ~1000 SYNs | `fast.log` screenshot |
| [**LAB 22 — Writing Detection Rules**](module05-network-defense/lab22-writing-detection-rules/) | Offline replay of the LAB 14 capture: ET Open caught nothing; own rules for PowerShell User-Agent (13 = 12 beacons + 1 upload), beacon rate (2 alerts; worker threads changed the count), Nmap raw SYN (2,000 alerts → 1 with threshold) | Rules file, rule-run screenshots |
| [**LAB 23 — Alert Triage and PCAP Correlation**](module05-network-defense/lab23-alert-triage-and-pcap-correlation/) | `eve.json` holds 2,013 flows (= LAB 14's conversations); the upload alert traced by `flow_id` to `POST /upload` → 200 and 240 packets in the PCAP; alert 43 s after the conversation started; a staged false positive suppressed by source without losing any LAB 14 detection | Correlation and tuning screenshots |
| [**LAB 24 — Staging the Incident**](module06-dfir-investigation/lab24-staging-the-incident/) | Incident produced on the lab VMs under a live sensor: script delivery to `%TEMP%`, jittered beacon (10–14 s) to a fake domain, subnet scan, fake customer list uploaded and hash-matched on both ends; 989 packets, 0 dropped, agreed by `tcpdump` and Suricata | Ground-truth table; capture published in LAB 25 |
| [**LAB 25 — Investigating from the Alert**](module06-dfir-investigation/lab25-investigating-from-the-alert/) | Investigation from the sensor's output only: 17 alerts decomposed by rule threshold; `flow_id` to a 94:1 outbound upload; exfiltrated customer list rebuilt with Export Objects, hash-matched at source, wire and destination; scan read as 510 ARP + 100 raw SYNs; hostname recovered from beacon URLs; evidence vs assumption table graded against ground truth | `lab24-incident.pcap`, `fast.log`, `eve.json` (SHA-256 verified) |
| [**LAB 26 — Timeline, IOCs and Final Report**](module06-dfir-investigation/lab26-timeline-iocs-and-report/) | The case handed over as an incident responder would: [final report](module06-dfir-investigation/lab26-timeline-iocs-and-report/final-report.md) ([PDF](module06-dfir-investigation/lab26-timeline-iocs-and-report/final-report.pdf)) (findings, ATT&CK, evidence vs assumption, limitations, recommendations, reproducibility), [timeline](module06-dfir-investigation/lab26-timeline-iocs-and-report/timeline.md) in UTC on one clock, [IOCs](module06-dfir-investigation/lab26-timeline-iocs-and-report/iocs.md), [chain of custody](module06-dfir-investigation/lab26-timeline-iocs-and-report/chain-of-custody/) | Built on LAB 25's hashed evidence |

---

## Lab environment

| Component | Detail |
|---|---|
| Analyst VM | Kali Linux 2026.1 |
| Target VM | Windows 10 Enterprise LTSC |
| Hypervisor | VirtualBox |
| Lab network | Host-only, `192.168.56.0/24`, for all lab traffic. A separate NAT adapter per VM is used only for updates and tool installation. |
| Scope rule | All scanning and testing is limited to VMs I own. No third-party networks are scanned. |

---

## Repository structure

```
network-defense-traffic-investigation-lab/
├── README.md                              ← you are here
├── LICENSE
├── methodology/
│   └── chain-of-custody/                  ← procedure, registers and form templates
├── module00-lab-environment/              ← VMs, network modes, isolation
├── module01-networking-fundamentals/
│   ├── README.md                          ← module overview and lab index
│   ├── lab01-network-communication/
│   │   ├── README.md                      ← lab write-up
│   │   ├── screenshots/
│   │   └── evidence/                      ← PCAP + SHA256SUMS
│   ├── lab02-dns-and-tcp/
│   ├── lab03-routing-and-traceroute/
│   └── lab04-ports-and-connections/
├── module02-network-architecture/
├── module03-traffic-analysis/
├── module04-network-reconnaissance/
├── module05-network-defense/
└── module06-dfir-investigation/
```

Each lab is self-contained: a write-up, screenshots, and the hashed evidence it analyses.

---

## Standards referenced

| Standard | Role in this project |
|---|---|
| RFC 3227 | Evidence collection and order of volatility (ARP cache, live connections, captures) |
| ISO/IEC 27037 | Identification, collection and preservation of digital evidence (save and hash captures immediately) |
| ISO/IEC 27041 | Suitability of investigative methods (POP-DFIR-001) |
| ISO/IEC 27042 | Analysis and interpretation of digital evidence |
| ISO/IEC 27043 | Incident investigation processes (POP-DFIR-001) |
| NIST SP 800-86 | Integrating forensic techniques into incident response, with network traffic as a data source |
| NIST SP 800-61 | Incident handling: detection, analysis, reporting (Modules 05–06) |
| Protocol RFCs | RFC 826 (ARP), RFC 792 (ICMP), and others per lab, as the technical basis of each analysis |

---

*Network Defense & Traffic Investigation Lab. Built and documented by Paulo Vaz. All activity takes place in an isolated, self-owned virtual lab. No third-party systems are tested and no personal data is published.*
