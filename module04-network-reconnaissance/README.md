# Module 04 — Network Reconnaissance

`Status: In progress`

## Objective

Map an authorised network and interpret the services found on it.

## Scope

Host discovery · port scanning · TCP connect vs SYN scan · service and OS detection · network mapping · NSE basics · documenting the exposure surface.

**Scope rule:** scans target only the VMs in this lab.

**Main tool:** Nmap.

---

## Labs

| Lab | Topic | Status |
|---|---|---|
| [**LAB 16 — Host Discovery: ARP vs Ping**](lab16-host-discovery/) | ARP sweep vs ICMP-only sweep of the lab /24; why a host firewall hides a host from ping but not from ARP; a forgotten manual firewall exception found and closed | ✅ Complete |
| LAB 17 — Port Scanning | Opening services on the Windows VM; open / closed / filtered; TCP connect vs SYN scan, compared in a capture | ⬜ Planned |
| LAB 18 — Service and OS Detection | Services on Kali; `-sV` and `-O`; banners and TTL as clues, and how they can be faked | ⬜ Planned |
| LAB 19 — NSE and Exposure Map | Nmap scripts; final map of what the lab exposes and what should be closed | ⬜ Planned |

---

## Key takeaways

- **The answer depends on the question.** ARP and ping sweeps of the same network returned 4 and 2 hosts.
- **On a local segment, ARP finds everyone;** a host firewall cannot hide from it without leaving the network.
- **"No reply to ping" is consistent with a filtered host, not an absent one.**
- **Temporary firewall exceptions drift into permanent exposure** unless they are tracked.
