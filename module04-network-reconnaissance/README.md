# Module 04 — Network Reconnaissance

`Status: Complete`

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
| [**LAB 17 — Port Scanning: Open, Closed, Filtered, and SYN vs Connect**](lab17-port-scanning/) | Firewall rules produce each port state; Windows stealth mode turns an empty port into `filtered`; SYN vs connect scan compared packet by packet, with the raw-SYN fingerprint | ✅ Complete |
| [**LAB 18 — Service and OS Detection: Reading the Badge, and Faking It**](lab18-service-and-os-detection/) | `-O` on a stealthy Windows host (family yes, version no); `-sV` reading OpenSSH/Apache banners; version detection fooled by a fake banner | ✅ Complete |
| [**LAB 19 — NSE Scripts and the Lab's Exposure Map**](lab19-nse-and-exposure-map/) | SMB NSE scripts without credentials; all-port scans of both VMs; exposure map; removal of the module's firewall exceptions, verified | ✅ Complete |

---

## Key takeaways

- **The answer depends on the question.** ARP and ping sweeps of the same network returned 4 and 2 hosts.
- **On a local segment, ARP finds everyone;** a host firewall cannot hide from it without leaving the network.
- **"No reply to ping" is consistent with a filtered host, not an absent one.**
- **Temporary firewall exceptions drift into permanent exposure** unless they are tracked.
- **An empty port on Windows looks filtered, on Linux closed:** the port state depends on the target OS as well as the firewall.
- **A SYN scan never reaches the service; a connect scan does.** That decides which logs can show it.
- **Version detection mostly reads what the service says about itself,** and a banner can be forged in one line.
- **A scan shows the claim; the host confirms the fact.**
- **A scan's conclusion is bounded by its coverage:** port 7680 only appeared with `-p-`.
- **Close what you open, and verify it from the outside.**
