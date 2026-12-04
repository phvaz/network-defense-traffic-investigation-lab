# LAB 19 — NSE Scripts and the Lab's Exposure Map

`Module 04 — Network Reconnaissance` · `nmap NSE · nmap -p- · ss · PowerShell` · `Date: 2026-11-30` · `Status: Complete`

## Objective

Close Module 04 the way a real assessment closes:

1. Go beyond "port open" and **ask the service questions** without credentials (Nmap Scripting Engine, NSE).
2. Scan **every** TCP port of both lab VMs, not just the common 1,000.
3. Write the **exposure map**: what is reachable, where it came from, what should be closed.
4. **Remove** the exceptions this module added, and verify the result.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | NSE results on SMB, full-range scans of both VMs, the verification scan after cleanup |

Scope: the Windows VM and the Kali VM only. The physical host (`192.168.56.1`) was not scanned.

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Scanner | Kali Linux 2026.1, Nmap 7.991 | `192.168.56.102` |
| Target | Windows 10 VM; LAB 17 rules `LAB17-445` and `LAB17-8080` still in place | `192.168.56.101` |
| Target | Kali itself; `ssh` and `apache2` stopped after LAB 18 | `192.168.56.102` |

The Nmap banner changed from 7.98 to 7.991 between LAB 18's version scan and its fake-banner step. It is noted as observed; it does not change any result here.

## 2. Key concepts

| Term | Definition |
|---|---|
| **NSE** | Nmap Scripting Engine: small scripts that speak a service's protocol and report what it reveals |
| **SMB dialect** | Version of the Windows file-sharing protocol (1.0 is the one abused by WannaCry/EternalBlue) |
| **SMB signing** | Cryptographic seal on each SMB message; if not required, messages can be relayed or tampered with in transit |
| **`-p-`** | Scan all 65,535 TCP ports |
| **Exposure map** | Inventory of what each host exposes, with origin and decision |

---

## 3. Asking SMB questions without a password

```console
$ sudo nmap -p 445 --script smb-protocols,smb2-security-mode,smb2-time 192.168.56.101
```

![NSE: SMB dialects 2.0.2 to 3.1.1, signing enabled but not required, server time](screenshots/01-nse-smb-dialects-signing-time.png)

**Prediction:** Windows would refuse to answer an unauthenticated stranger. **Result:** it answered all three, in 8.36 s.

| Script | Answer | Reading |
|---|---|---|
| `smb-protocols` | dialects 2.0.2, 2.1, 3.0, 3.0.2, 3.1.1 | **SMBv1 not offered.** The EternalBlue/WannaCry path is closed. |
| `smb2-security-mode` | `Message signing enabled but not required` | **Finding.** Signing is optional, the Windows 10 client default. This is consistent with exposure to SMB relay/tampering by anyone positioned in the path. |
| `smb2-time` | `2026-11-30T17:44:04`, `start_date: N/A` | Server clock matches the scanner's (scan started 17:44). Boot time not disclosed. |

The door stayed locked, but the intercom gave away the protocol versions, the security policy and the clock. For DFIR, a remotely readable clock is also useful: it tells whether this host's log timestamps can be trusted against other sources.

## 4. Every port, both VMs

```console
$ sudo nmap -p- -T4 192.168.56.101
```

![Windows full range: 445 and 7680 open, 65533 filtered, 100.62 s](screenshots/02-windows-all-ports-445-and-7680.png)

**Prediction:** everything filtered except 445. **Result:** almost. A second port appeared:

| Port | Service | Explanation |
|---|---|---|
| 445 | SMB | Opened on purpose in LAB 17 (`LAB17-445`) |
| **7680** | `pando-pub` (Nmap's label) | Consistent with **Windows Update Delivery Optimization**, which shares update pieces with peers on the LAN and is allowed by a **built-in** firewall rule |

Port 7680 is not in Nmap's default top-1000 list, which is why the LAB 17 scans never showed it. A scan's conclusions are bounded by the ports it covered.

For Kali, a raw SYN scan of its own address was abandoned (ETA ~1 h: replies to a host's own address do not come back through the interface Nmap listens on, so every port looked silent). A connect scan and the host's own socket table were used instead:

```console
$ sudo nmap -sT -p- 192.168.56.102
$ sudo ss -tlnp
```

![Kali: 65535 closed in 1.15 s, ss lists no listening sockets](screenshots/03-kali-all-ports-closed-nothing-listening.png)

All 65,535 ports **closed** (`conn-refused`) in 1.15 s, and `ss` lists no listening TCP socket. The outside view and the inside view agree. The timing difference (1.15 s vs 100.62 s) is closed vs filtered: Linux refuses instantly, Windows stays silent.

## 5. Exposure map

| Host | Exposure | Origin | Decision |
|---|---|---|---|
| Windows `.101` | TCP 445 SMB (v2/v3, no v1) | Lab rule `LAB17-445` | **Remove** |
| Windows `.101` | SMB signing optional | Windows default | Recommend *required* signing where SMB must stay reachable |
| Windows `.101` | TCP 8080 allowed, nothing listening | Lab rule `LAB17-8080` | **Remove** (dead rule) |
| Windows `.101` | TCP 7680 Delivery Optimization | Windows default rule | Keep, documented; restrict LAN peering if not needed |
| Windows `.101` | ICMP echo | Was allowed by a manual rule | Already disabled in LAB 16 |
| Kali `.102` | No listening TCP services | `ssh`/`apache2` stopped | OK |

## 6. Cleanup and verification

The two rules created in LAB 17 were deleted on the Windows VM:

```powershell
Remove-NetFirewallRule -DisplayName "LAB17-445","LAB17-8080"
```

```console
$ sudo nmap -p 445,7680,8080 192.168.56.101
```

![After cleanup: 445 filtered, 7680 open, 8080 filtered](screenshots/04-after-cleanup-445-filtered-7680-open.png)

| Port | Before | After |
|---|---|---|
| 445 | open | **filtered** |
| 8080 | filtered (allowed, empty) | filtered (no rule) |
| 7680 | open | open (default, documented) |

The exceptions this module added are gone and verified from the network side. Naming the rules explicitly in LAB 17 is what made this a one-line removal, unlike the GUID-named rule found in LAB 16.

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | SMB answered dialect, signing and time queries without credentials | Unauthenticated protocol negotiation leaks configuration |
| 2 | No SMBv1 dialect offered | Consistent with SMBv1 disabled |
| 3 | Signing enabled but not required | Configuration weakness worth reporting |
| 4 | 7680 open, found only with `-p-` | Default-allowed service missed by top-1000 scans |
| 5 | Kali: 65,535 closed, no listeners | Outside scan and host socket table agree |
| 6 | After cleanup: 445 filtered, 7680 open | Lab-added exposure removed; default exposure remains and is documented |

## 8. Why this matters for defence and DFIR

- **Unauthenticated does not mean uninformative.** Protocol handshakes answer questions before any login.
- **State the coverage of every scan.** "Only 445 was open" was true for 1,000 ports and false for 65,535.
- **Confirm from both sides.** A network scan and the host's own socket table are independent sources; agreement strengthens the conclusion.
- **Close what you open, and verify it.** An exception is finished only when its removal is verified from the outside.

## 9. Lab state after this lab (end of Module 04)

- Windows VM: `LAB17-445` and `LAB17-8080` **removed**; `ICMPv4-In` disabled; Delivery Optimization (7680) left at default.
- Kali: no listening TCP services.

---

## 10. Verification Q&A

1. **How was SMB's configuration learned without a password?**
   The NSE scripts `smb-protocols`, `smb2-security-mode` and `smb2-time` only use the SMB negotiation, which happens before authentication. It revealed the dialects (no SMBv1), signing "enabled but not required", and the server time.
2. **Why was port 7680 not found in the earlier labs?**
   Earlier scans covered Nmap's top 1,000 ports. 7680 (Delivery Optimization) is outside that list and appeared only with `-p-`. Every scan result is true only for the ports it covered.
3. **Why compare the Kali scan with `ss` on Kali?**
   They are independent sources: one from the network, one from the host's own socket table. Both said "nothing listening", which strengthens the conclusion.

---

## 11. References

Nmap Scripting Engine documentation (`smb-protocols`, `smb2-security-mode`, `smb2-time`) · Microsoft Learn, "Overview of Server Message Block signing" · MITRE ATT&CK T1046.
