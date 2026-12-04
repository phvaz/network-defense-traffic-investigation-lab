# LAB 18 — Service and OS Detection: Reading the Badge, and Faking It

`Module 04 — Network Reconnaissance` · `nmap -sV -O · netcat · ncat · curl` · `Date: 2026-11-30` · `Status: Complete`

## Objective

LAB 17 found which doors are open. This lab asks **what is behind them**:

1. Which program and version answers on each open port (`-sV`)?
2. Which operating system is the host running (`-O`)?
3. Where does that information actually come from, and **can it be trusted**?

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | OS detection on the Windows VM, version detection on Kali's real services, the same detection fooled by a fake banner |

All scans targeted only the lab VMs (the Windows VM and Kali itself).

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Scanner | Kali Linux 2026.1, Nmap 7.98 | `192.168.56.102` |
| Target 1 | Windows 10 VM; only TCP 445 reachable (LAB 17 rule `LAB17-445`) | `192.168.56.101` |
| Target 2 | Kali itself, with `ssh` and `apache2` started for this lab | `127.0.0.1` |

## 2. Key concepts

| Term | Definition |
|---|---|
| **`-sV`** | Service/version detection: connect to open ports and identify the program |
| **`-O`** | OS detection: send unusual probes and compare replies with a fingerprint database |
| **Banner** | Text a service sends on its own when a client connects ("I am X version Y") |
| **TTL hint** | Initial TTL differs by OS family (Windows 128, Linux 64), seen in LAB 17 |

---

## 3. Windows VM: a confident family, an uncertain version

```console
$ sudo nmap -sV -O 192.168.56.101
```

![OS detection: JUST GUESSING Windows 10/11/2019 at 92 %, warning about no closed port, microsoft-ds? with no version](screenshots/01-windows-os-just-guessing-no-closed-port.png)

**Prediction:** the TTL (128) will give away that it is Windows.

| Output | Meaning |
|---|---|
| `445/tcp open microsoft-ds?` with empty VERSION | SMB sends no banner; the service name is inferred from the port number, hence the `?` |
| `Warning: … could not find at least 1 open and 1 closed port` | Windows stealth mode (LAB 17) suppresses RST, so no `closed` port exists for the fingerprint tests to compare against |
| `Running (JUST GUESSING): Microsoft Windows 10\|11\|2019 (92%)` | Family identified, exact version not |
| 7 aggressive guesses, 85–92 % | Windows 10 1803 … Windows 11 … Server 2019 |
| `No exact OS matches … (test conditions non-ideal)` | Nmap's own calibrated conclusion |

The prediction held for the **family** (Windows), not for the **version**. The same stealth behaviour that hid empty ports in LAB 17 also degraded the OS fingerprint here: one control that reduces exposure also reduces what a scanner can learn. Nmap reports this as a guess, and so should an analyst: the result is *consistent with* Windows 10/11 or Server 2019.

## 4. Kali: services that introduce themselves

```console
$ sudo systemctl start ssh apache2
$ sudo nmap -sV -p 22,80 127.0.0.1
```

![Version detection: OpenSSH 10.2p1 Debian 5 and Apache httpd 2.4.66 (Debian), OS Linux](screenshots/02-kali-ssh-apache-versions-from-banners.png)

**Prediction:** this time the version will appear. **Result:** it did, in 6.29 s.

| Port | Nmap reported | Decomposed |
|---|---|---|
| 22 | `OpenSSH 10.2p1 Debian 5 (protocol 2.0)` | program OpenSSH, release 10.2p1, Debian package revision 5, SSH protocol 2 |
| 80 | `Apache httpd 2.4.66 ((Debian))` | Apache HTTP Server 2.4.66, Debian build |
| — | `Service Info: OS: Linux` | inferred from "Debian" in the banners, **without** `-O` |

The raw banners, read by hand:

```console
$ nc 127.0.0.1 22
SSH-2.0-OpenSSH_10.2p1 Debian-5

$ curl -sI http://127.0.0.1 | grep -i server
Server: Apache/2.4.66 (Debian)
```

Nmap's answer is these two strings, reformatted. The services volunteered everything.

## 5. Fooling version detection with a fake banner

A banner is plain text with no signature, so nothing stops a program from sending a false one. A one-line fake "SSH server" was started on port 2222, answering every connection with the banner of an old OpenSSH release (7.4, from 2016):

```console
# terminal 1
$ ncat -lk -p 2222 -c 'echo SSH-2.0-OpenSSH_7.4'
# terminal 2
$ sudo nmap -sV -p 2222 127.0.0.1
```

![nmap reports OpenSSH 7.4 on port 2222](screenshots/03-fake-banner-nmap-reports-openssh-7-4.png)

Nmap reported `2222/tcp open ssh OpenSSH 7.4 (protocol 2.0)` in 0.18 s. There is no SSH server on that port: just `ncat` printing one line.

Why this matters: a ten-year-old version suggests many publicly known, long-fixed vulnerabilities. A scanner-driven attacker (or an automated vulnerability report) would rank this port as a priority target, on the strength of a single forged line. The reverse also works: a real, outdated service can hide behind a modern-looking banner.

---

## 6. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | Windows OS: `JUST GUESSING`, 7 candidates, 85–92 % | OS family is identifiable remotely; exact version is not, under these conditions |
| 2 | Warning: no closed port found | Consistent with Windows stealth mode limiting the fingerprint (link to LAB 17) |
| 3 | `microsoft-ds?`, no version | SMB gives no banner; the label is a port-number inference |
| 4 | OpenSSH and Apache versions reported exactly | Both services announce themselves; `-sV` reads the banner |
| 5 | OS `Linux` reported without `-O` | Inferred from banner text, not from packet behaviour |
| 6 | Fake banner → `OpenSSH 7.4` | Banner-based detection reports a claim, not a verified fact |

## 7. Why this matters for defence and DFIR

- **Network evidence shows what a service claims; the host confirms what is installed.** A version from a scan is an indicator, to be verified on the host (package list, binary version) before it is written up as fact.
- **Banners are exposure.** Exact version strings help attackers pick exploits. Many services can be configured to reveal less (for example Apache `ServerTokens Prod`).
- **Deception works both ways.** Fake banners are a defensive technique (honeypots, tarpits) and an attacker technique (hiding a real service or a backdoor behind an innocent label).
- **Calibrate like the tool does.** Nmap itself writes "JUST GUESSING" and "No exact OS matches"; an analyst's report should keep that uncertainty instead of rounding it up.

## 8. Lab state after this lab

- Kali: `ssh` and `apache2` stopped again (`sudo systemctl stop ssh apache2`); the `ncat` fake service stopped with `Ctrl+C`.
- Windows VM: rules `LAB17-445` and `LAB17-8080` still enabled (for LAB 19); `ICMPv4-In` disabled.

---

## 9. Verification Q&A

1. **Why did Nmap only "guess" the Windows version?**
   OS detection works best with at least one open and one closed port. The Windows VM had no closed port (no RST from empty ports, LAB 17), so the fingerprint was incomplete. The family was clear; the version was not.
2. **Where did the exact OpenSSH and Apache versions come from?**
   From the services themselves: the SSH identification string and the HTTP `Server` header. `-sV` reads what the service announces.
3. **What did the fake banner on port 2222 show?**
   That version detection reports a claim. A one-line `ncat` listener was reported as `OpenSSH 7.4`. A version found by a scan must be confirmed on the host before it is written up as fact.

---

## 10. References

Nmap Reference Guide, "Service and Version Detection" and "OS Detection" · RFC 4253 (SSH protocol version exchange) · RFC 9110 (HTTP `Server` header) · MITRE ATT&CK T1046.
