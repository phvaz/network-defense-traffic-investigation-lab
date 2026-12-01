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
| LAB 21 — Suricata: First Alerts | Install the IDS on Kali; first alerts from scans launched by the Windows VM | ⬜ Planned |
| LAB 22 — Writing Detection Rules | Own rules for the Nmap SYN fingerprint, the PowerShell beacon and the upload from LAB 14; tested offline on earlier captures | ⬜ Planned |
| LAB 23 — Alert Triage and PCAP Correlation | From alert to packets; false positives and tuning | ⬜ Planned |
| LAB 24 — IPS Mode (optional) | Suricata dropping instead of alerting | ⬜ Planned |

---

## Key takeaways

- **Default deny, explicit exceptions.**
- **Without state, a firewall drops the replies to its own host's traffic.**
- **A firewall drop log is evidence of attempts that no application ever saw,** and packet shape in it (window size, TTL) can point to the tool.
