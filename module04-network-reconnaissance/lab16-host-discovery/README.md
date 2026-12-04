# LAB 16 — Host Discovery: ARP vs Ping

`Module 04 — Network Reconnaissance` · `nmap · Windows Defender Firewall · PowerShell` · `Date: 2026-11-30` · `Status: Complete`

## Objective

Answer the first question of any reconnaissance, offensive or defensive: **which hosts are alive on this network?**

Then show that the answer depends on **how** you ask. The same `/24` was swept twice, once with ARP and once with ICMP echo (ping) only, and a host-based firewall was used to make the Windows VM disappear from one method and not the other.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | The three sweeps (ARP, ping-only, ping-only after a firewall change + ARP again) |

No packet capture was taken: the evidence here is the scanner output itself. Every scan targeted only the isolated host-only network of this lab.

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Scanner | Kali Linux 2026.1, Nmap 7.98 | `192.168.56.102` (`eth1`, host-only) |
| Target | Windows 10 VM, Windows Defender Firewall on | `192.168.56.101` |
| Also on the segment | Physical host (VirtualBox host-only adapter) | `192.168.56.1` |
| Also on the segment | VirtualBox host-only DHCP server | `192.168.56.100` |

Before starting, Kali's NAT adapter (`eth0`, `10.0.2.15`) was confirmed to reach the internet by IP and by name, ruling out the name-resolution problem on Kali that had to be fixed before this module started. A side note from that check: `8.8.8.8` answered with **TTL 64**, while a real reply crossing the internet would arrive lower (typically ~115). The VirtualBox NAT engine answers the ping itself, so that TTL describes VirtualBox, not Google. TTL as a clue comes back in LAB 18.

---

## 2. Key concepts

| Term | Definition |
|---|---|
| **Host discovery** | Finding which addresses have a live host, before looking at ports |
| **Ping sweep** | Sending ICMP echo requests to every address in a range |
| **ARP sweep** | Asking "who has this IP?" on the local segment for every address |
| **`-sn`** | Nmap: discovery only, no port scan |
| **`-PE`** | Nmap: use ICMP echo for discovery |
| **`--disable-arp-ping`** | Nmap: do not use ARP, even on the local segment |

---

## 3. Sweep 1 — default discovery as root (ARP)

```console
$ sudo nmap -sn 192.168.56.0/24
```

![ARP sweep: 4 hosts up in 2.48 seconds](screenshots/01-arp-sweep-4-hosts-2s.png)

| Address | What it is | MAC (OUI) |
|---|---|---|
| `.1` | Physical host, host-only adapter | `0A:00:27:…` (VirtualBox host adapter) |
| `.100` | VirtualBox DHCP server | `08:00:27:…` (VirtualBox NIC) |
| `.101` | Windows VM | `08:00:27:…` (VirtualBox NIC) |
| `.102` | Kali itself | none listed (it does not ARP for itself) |

**4 hosts, 256 addresses in 2.48 s.** Run as root against the scanner's own subnet, Nmap discovers hosts with ARP. ARP sits below IP, and a host that does not answer ARP cannot receive any traffic at all, so a host-based firewall leaves it alone. Every live host shows up.

---

## 4. Sweep 2 — ping only

```console
$ sudo nmap -sn -PE --disable-arp-ping 192.168.56.0/24
```

![Ping-only sweep: 3 hosts up in 41.17 seconds, the physical host is missing](screenshots/02-ping-only-sweep-host-pc-hidden.png)

**Prediction:** the Windows VM would disappear, because Windows Firewall blocks inbound ping by default.

**Result:** the prediction was wrong, in an instructive way.

| | Sweep 1 (ARP) | Sweep 2 (ping) |
|---|---|---|
| Hosts up | 4 | 3 |
| Missing | — | `.1` (physical host) |
| Duration | 2.48 s | 41.17 s (~16×) |

- The **physical host** disappeared, consistent with its firewall dropping inbound ICMP echo.
- The **Windows VM answered**, so something on it allowed ping (investigated in section 5).
- The sweep was ~16× slower: for each of the ~250 empty addresses, Nmap waits for a reply that never comes before giving up, whereas ARP failures resolve quickly on the local segment.
- The MAC addresses reported in this mode (`00:00:FF:…` "Camtec", `00:00:80:…` "Cray") do not match the ones seen over ARP (`08:00:27:…`). They are recorded as observed but **not relied upon**: they are inconsistent with every other source and most likely a display artefact of this scan mode, not the hosts' real addresses.

---

## 5. Why the Windows VM answered ping

The enabled ICMPv4 inbound rules on the Windows VM were listed (PowerShell, as Administrator):

```powershell
Get-NetFirewallRule | Where-Object { $_.Enabled -eq 'True' -and $_.DisplayName -like '*ICMPv4*' } | Select-Object Name, DisplayName, Profile
```

```text
Name                                   DisplayName
----                                   -----------
CoreNet-ICMP4-DUFRAG-In                Rede Principal - Fragmentação de Destino Inacessível Necessária (ICMPv4-Entrada)
{B8BF788A-B492-485E-96D9-F3408CB3DE41} ICMPv4-In
```

- `CoreNet-ICMP4-DUFRAG-In` is a built-in rule for "fragmentation needed" messages (path MTU discovery), not echo requests.
- `ICMPv4-In` has a **GUID as its internal name**, which built-in rules do not use. That is consistent with a rule **created manually**, most likely when ping was enabled for the Module 01 labs, and then forgotten.

This is a small but real finding: **a temporary exception outlived its purpose** and changed what the host exposed. The rule was disabled:

```powershell
Disable-NetFirewallRule -DisplayName "ICMPv4-In"
```

---

## 6. Sweep 3 — both methods again, after the change

**Prediction:** ARP would find about twice as many hosts as ping.

```console
$ sudo nmap -sn -PE --disable-arp-ping 192.168.56.0/24
$ sudo nmap -sn 192.168.56.0/24
```

![After disabling the rule: ping-only finds 2 hosts in 38 s, ARP finds 4 in 2.5 s](screenshots/03-icmp-rule-off-ping-2-hosts-arp-4-hosts.png)

| Method | Hosts up | Who | Duration |
|---|---|---|---|
| Ping only | **2** | `.100`, `.102` | 38.01 s |
| ARP | **4** | `.1`, `.100`, `.101`, `.102` | 2.54 s |

Exactly double. The Windows VM is now invisible to ping and still fully visible to ARP. Only the VirtualBox DHCP server and the scanner itself answer ICMP.

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | ARP sweep found 4 hosts in every run | On a local segment, ARP discovery is not affected by host firewalls |
| 2 | Ping sweep missed the physical host from the start | Consistent with its firewall dropping inbound ICMP echo (no reply of any kind) |
| 3 | Ping sweep found the Windows VM until a custom rule `ICMPv4-In` was disabled | The VM's exposure to ping came from a manual exception, not from the default configuration |
| 4 | After the change, ping found 2 hosts and ARP 4 | "No reply to ping" is consistent with a firewalled host, **not** with an absent one |
| 5 | Ping sweeps took 38–41 s vs ~2.5 s for ARP | Timeouts on silent addresses dominate the cost of ICMP discovery |

## 8. Why this matters for defence and DFIR

- **An attacker on the same segment sees everything.** ARP discovery cannot be hidden from by a host firewall, which is why segmentation (Module 02 VLANs and ACLs) matters: it limits who shares a segment.
- **An attacker outside the segment has no ARP.** Across a router only IP-level probes are left (ICMP, or TCP probes to ports). A host that drops ping can still be found if it answers on a port, which is the subject of LAB 17.
- **Absence is not evidence of absence.** A host missing from a ping sweep, or from an inventory built on one, may simply be filtering ICMP.
- **Temporary exceptions should be tracked.** The forgotten `ICMPv4-In` rule is the kind of drift an exposure review (LAB 19) is meant to catch.
- **The other side of LAB 14.** LAB 14 analysed the 2,000 unanswered SYNs of an Nmap scan as a pattern in a capture; here the same tool is run hands-on to see how it decides what is "up".

## 9. Lab state after this lab

- Windows VM rule `ICMPv4-In`: **disabled** (kept, can be re-enabled with `Enable-NetFirewallRule -DisplayName "ICMPv4-In"`).

---

## 10. Verification Q&A

1. **Why did the ARP sweep find the physical host when the ping sweep did not?**
   On a local segment every IPv4 packet needs the target's MAC first, so hosts answer ARP regardless of their IP-level firewall. The host's firewall acted on ICMP echo, not on ARP.
2. **A host does not answer ping. What can be concluded?**
   Only that it did not answer ICMP echo. In this lab two hosts that were up (the physical host, then the Windows VM) stayed silent to ping and were still found by ARP. "No reply" is not "not there".
3. **Why did the ping sweeps take 38–41 s and the ARP sweep about 2.5 s?**
   Most addresses are empty. With ICMP, Nmap has to wait for a timeout on each silent address; on the local segment, ARP resolves the whole /24 much faster.

---

## 11. References

Nmap Reference Guide, "Host Discovery" · RFC 826 (ARP) · RFC 792 (ICMP) · MITRE ATT&CK T1018 (Remote System Discovery).
