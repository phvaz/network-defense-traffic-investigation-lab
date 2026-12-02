# Module 05 — Network Defense

`Status: In progress`

## Objective

Implement defensive and monitoring controls, and identify potentially malicious activity.

## Scope

Firewall fundamentals · stateful inspection · iptables/nftables · UFW · ACLs · NAT · IDS vs IPS · signature-based detection · network security monitoring · Suricata rules and alert logs · correlating alerts with PCAPs.

**Main tools:** Linux firewalling (nftables/UFW), Suricata.

---

## Labs

| Lab | Topic | Status |
|---|---|---|
| [**LAB 20 — Host Firewall with nftables: Default Deny, State, and Logging**](lab20-host-firewall-nftables/) | Default-deny input chain on Kali; stateless failure and the `ct state` fix; drop logging read as evidence of an Nmap scan | ✅ Complete |
| [**LAB 21 — Suricata: First Alerts**](lab21-suricata-first-alerts/) | ET Open on Kali; a scan that raised nothing (rule disabled, then wrong direction for an internal attacker); one thresholded alert for ~1000 SYNs | ✅ Complete |
| [**LAB 22 — Writing Detection Rules**](lab22-writing-detection-rules/) | Three own rules replayed on the LAB 14 capture: PowerShell User-Agent (13 alerts), beacon rate (2), Nmap raw SYN (2,000 → 1 with threshold); ET Open caught none of it | ✅ Complete |
| [**LAB 23 — Alert Triage and PCAP Correlation**](lab23-alert-triage-and-pcap-correlation/) | One alert followed through `flow_id` to 240 packets; alert time ≠ activity start; a deliberate false positive tuned away by suppression (benign 1 → 0, LAB 14 16 → 16) | ✅ Complete |
| LAB 24 — IPS Mode (optional) | Suricata dropping instead of alerting | ⬜ Planned |

---

## Key takeaways

- **Default deny, explicit exceptions.**
- **Without state, a firewall drops the replies to its own host's traffic.**
- **A firewall drop log is evidence of attempts that no application ever saw,** and packet shape in it (window size, TTL) can point to the tool.
- **An IDS alert depends on the rule being enabled and on address groups that match the network;** an internal attacker can fall outside `$EXTERNAL_NET`.
- **A rule is tested like a hypothesis:** replay known evidence, predict the count, and tune until one event gives one readable alert.
- **An alert is a pointer;** `flow_id` joins it to the conversation and the packets, and tuning is only valid after re-testing known-bad evidence.
