# LAB 17 — Port Scanning: Open, Closed, Filtered, and SYN vs Connect

`Module 04 — Network Reconnaissance` · `nmap · tcpdump · Windows Defender Firewall · PowerShell` · `Date: 2026-11-30` · `Status: Complete`

## Objective

LAB 16 answered "who is alive?". This lab asks the next question: **which doors are open?**

1. Scan the Windows VM with its firewall at default and read the result.
2. Open the firewall deliberately and **produce** each port state.
3. Compare the two classic TCP scans, SYN (`-sS`) and connect (`-sT`), packet by packet.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | Scanner output before/after the firewall change, `--reason` comparison, live `tcpdump` of both scan types |

Every scan targeted only the VMs on the isolated host-only network.

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Scanner | Kali Linux 2026.1, Nmap 7.98 | `192.168.56.102` |
| Target | Windows 10 VM, Windows Defender Firewall on | `192.168.56.101` |

The Windows VM still had the LAB 16 change in place (custom `ICMPv4-In` rule disabled).

## 2. Key concepts

| Term | Definition |
|---|---|
| **open** | Target answers the SYN with `SYN/ACK`: a program is listening |
| **closed** | Target answers with `RST`: reachable, nothing listening |
| **filtered** | No answer at all: something dropped the probe |
| **SYN scan (`-sS`)** | Half-open: sends SYN, reads the reply, tears down with RST before the handshake completes |
| **Connect scan (`-sT`)** | Asks the operating system to make a full connection, then aborts it |
| **`--reason`** | Nmap shows which reply each port state was based on |

---

## 3. Default scan: everything filtered

```console
$ sudo nmap 192.168.56.101
```

![1000 filtered ports in 30 seconds](screenshots/01-default-scan-1000-filtered.png)

**Prediction:** mostly open, a good share filtered, a few closed.
**Result:** **0 open, 0 closed, 1000 filtered** in 30.02 s.

The default firewall drops every unsolicited inbound probe silently. This is the same behaviour analysed in the LAB 14 capture (2,000 SYNs, zero replies), now seen in Nmap's own output. The 30 s is the cost of silence: with no reply on any port, Nmap waits and retries before giving up on each one.

## 4. Producing the port states

Two narrowly scoped rules were added on the Windows VM (PowerShell, as Administrator), allowing only the Kali VM:

```powershell
New-NetFirewallRule -DisplayName "LAB17-445"  -Direction Inbound -Protocol TCP -LocalPort 445  -RemoteAddress 192.168.56.102 -Action Allow
New-NetFirewallRule -DisplayName "LAB17-8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -RemoteAddress 192.168.56.102 -Action Allow
```

The names are explicit on purpose: LAB 16 found a forgotten rule with a GUID name, and these two must be easy to find and remove at the end of the module.

- **445** (SMB, file sharing): the Windows `Server` service listens on it by default.
- **8080**: nothing listens on it.

**Prediction:** 445 open, 8080 closed, everything else filtered.

![After the rules: 445 open, 999 filtered, 5.28 seconds](screenshots/02-after-rules-445-open-8080-hidden.png)

445 came up **open** as predicted. But **8080 did not show as closed**: it is counted among the 999 filtered ports. The scan also ran ~6× faster (30.02 s → 5.28 s), consistent with Nmap adjusting its timeouts once a real reply (0.6 ms round trip) gave it a measured RTT to work with.

### Why 8080 is filtered and not closed

The same port with nothing listening was checked on both operating systems, with `--reason`:

```console
$ sudo nmap -p 445,8080 --reason 192.168.56.101
$ sudo nmap -p 8080 --reason 127.0.0.1
```

![Windows 8080 no-response vs Linux 8080 reset](screenshots/03-reason-windows-filtered-vs-linux-closed.png)

| Host | Port | State | Reason | TTL |
|---|---|---|---|---|
| Windows | 445 | open | `syn-ack` | 128 |
| Windows | 8080 | **filtered** | `no-response` | — |
| Kali (itself) | 8080 | **closed** | `reset` | 64 |

The Linux kernel answers a SYN to an empty port with RST, as TCP expects. Windows stays silent even though the firewall allows the port. This is consistent with the **stealth mode** of Windows Defender Firewall, which suppresses RST replies for ports with no listening program. To a scanner, an empty allowed port on Windows looks the same as a blocked one.

The TTL column is a preview of LAB 18: Windows replies start at 128 and Linux at 64.

## 5. SYN scan vs connect scan, on the wire

`tcpdump` ran in a second terminal while each scan type probed port 445:

```console
# terminal 1
$ sudo tcpdump -i eth1 -n host 192.168.56.101 and port 445
# terminal 2
$ sudo nmap -sS -p 445 192.168.56.101
$ sudo nmap -sT -p 445 192.168.56.101
```

![tcpdump: SYN scan 3 packets, connect scan 4 packets](screenshots/04-tcpdump-syn-scan-3-packets-vs-connect-4.png)

**Prediction:** the connect scan generates "a lot more" packets.
**Result:** one more. Both report 445 open in about 0.1 s; the difference is only visible on the wire.

| | SYN scan (`-sS`) | Connect scan (`-sT`) |
|---|---|---|
| Packets | **3** | **4** |
| Sequence | `S` → `S.` → `R` | `S` → `S.` → `.` → `R.` |
| Handshake completed | No | **Yes**, then aborted |
| First SYN window | **1024** | 64240 |
| First SYN options | `mss 1460` only | `mss, sackOK, TS, nop, wscale` |
| Who built the SYN | Nmap, as a raw packet | The Linux kernel, normally |

Two takeaways:

1. **The handshake decides who sees the scan.** The Windows TCP stack answers the SYN itself; the program behind port 445 is handed the connection only after the handshake completes. The SYN scan never completes it, so only the network sees it. The connect scan completes it, so the service is woken up and can log the connection.
2. **The raw SYN is a fingerprint.** A SYN with a 1024-byte window and only an MSS option looks like no normal operating system's connection attempt. On the wire, that combination is consistent with an Nmap SYN scan. The connect scan blends in better at packet level, but is more visible to the service.

---

## 6. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | Default firewall: 1000/1000 ports filtered, 30 s | Silent drops hide services and slow the scanner down |
| 2 | Rule for 445 → `open` (`syn-ack`, TTL 128) | A listening service becomes visible as soon as the firewall allows it |
| 3 | Rule for 8080 → still `filtered` (`no-response`) | Consistent with Windows stealth mode: no RST from empty ports |
| 4 | Same empty port on Linux → `closed` (`reset`, TTL 64) | The filtered/closed distinction depends on the target OS, not only on firewall rules |
| 5 | SYN scan 3 packets, connect scan 4 | Only the connect scan completes the handshake |
| 6 | SYN scan SYN: `win 1024`, MSS only | Network-level fingerprint consistent with Nmap raw SYN scanning |

## 7. Why this matters for defence and DFIR

- **"Filtered" does not mean "nothing there".** Port 445 was running the whole time; only the firewall rule changed what a scanner could see.
- **Choose evidence by scan type.** A SYN scan leaves traces in network captures and firewall logs, not in service logs. A connect scan can appear in the service's own logs as a connection that opened and closed with no data.
- **The SYN fingerprint is detectable.** IDS rules (Module 05) can key on exactly this kind of crafted-packet signature.
- **Every firewall exception is exposure.** Port 445 is now reachable from Kali. It stays open on purpose for LAB 18 and LAB 19, and the two `LAB17-*` rules are to be removed at the end of the module.

## 8. Lab state after this lab

- Windows VM rules `LAB17-445` and `LAB17-8080`: **enabled**, scoped to `192.168.56.102` (remove with `Remove-NetFirewallRule -DisplayName "LAB17-445","LAB17-8080"`).
- Windows VM rule `ICMPv4-In`: disabled (from LAB 16).

---

## 9. Verification Q&A

1. **What is the difference between `open`, `closed` and `filtered`?**
   `open`: the port answered SYN/ACK (445 after its rule). `closed`: the host answered RST (8080 on Kali). `filtered`: no answer at all, so Nmap cannot tell (every port behind the default Windows firewall, and 8080 on Windows even with a rule).
2. **Why was the same empty port 8080 `filtered` on Windows but `closed` on Linux?**
   Linux answers a SYN to an empty port with RST. Windows sent nothing back, which is consistent with its firewall's stealth behaviour. The state depends on the target OS, not only on the rules.
3. **Why does a SYN scan use 3 packets per open port and a connect scan 4?**
   SYN scan: SYN → SYN/ACK → RST from the scanner, so the handshake never completes. Connect scan: SYN → SYN/ACK → ACK (completed by the OS) → RST.
4. **What in the probe points to Nmap rather than an ordinary client?**
   The raw SYN had window 1024 and only an MSS option, unlike the operating system's own SYNs (window 64240 with several options).

---

## 10. References

Nmap Reference Guide, "Port Scanning Basics" and "Port Scanning Techniques" · RFC 9293 (TCP) · MITRE ATT&CK T1046 (Network Service Discovery).
