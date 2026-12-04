# LAB 20 — Host Firewall with nftables: Default Deny, State, and Logging

`Module 05 — Network Defense` · `nftables · nmap (Windows) · journalctl` · `Date: 2026-12-01` · `Status: Complete`

## Objective

Module 04 attacked. Module 05 defends, so the roles flip: **the Windows VM scans, Kali defends.**

1. Build a default-deny inbound firewall on Kali that allows a single service to a single client.
2. See what a firewall **without state** breaks, and fix it with connection tracking.
3. Make the firewall **log** what it drops, and read the attacker in that log.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | Scans from Windows before/after, the ruleset, the stateless failure, the stateful fix, the drop log and counter |

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Attacker | Windows 10 VM, Nmap 7.993 for Windows + Npcap 1.90 (installed for this module) | `192.168.56.101` |
| Defender | Kali Linux 2026.1, `ssh` (22) and `apache2` (80) running | `192.168.56.102` |

The Windows VM resolves Kali as `intranet.acme.lab`, a `hosts` file entry left on purpose since LAB 13.

## 2. Key concepts

| Term | Definition |
|---|---|
| **nftables (`nft`)** | Linux kernel firewall; rules grouped in tables and chains |
| **`hook input`** | Chain applies to packets addressed to this host |
| **`policy drop`** | Whatever no rule accepts is silently discarded (default deny) |
| **Stateless** | Each packet judged alone, with no memory of the conversation |
| **Stateful (`ct state`)** | Connection tracking: replies to known connections are recognised and allowed |
| **`log` / `counter`** | Write matching packets to the kernel log / count packets and bytes |

---

## 3. Baseline: no firewall

From Windows (PowerShell as Administrator):

```powershell
nmap -p 22,80,443 192.168.56.102
```

![No firewall: 22 open, 80 open, 443 closed, 0.15 s](screenshots/01-baseline-no-firewall-22-80-open-443-closed.png)

**Prediction:** open, open, closed. **Result:** exactly that, in 0.15 s. Without a firewall, Linux answers an empty port with RST (LAB 17).

## 4. Default deny, one exception

```console
$ sudo nft add table inet lab20
$ sudo nft add chain inet lab20 entrada '{ type filter hook input priority 0 ; policy drop ; }'
$ sudo nft add rule inet lab20 entrada iif lo accept
$ sudo nft add rule inet lab20 entrada ip saddr 192.168.56.101 tcp dport 22 accept
$ sudo nft list ruleset
```

![Ruleset: policy drop, loopback, SSH from the Windows VM only](screenshots/02-nftables-ruleset-drop-all-allow-ssh-from-windows.png)

![After the firewall: 22 open, 80 and 443 filtered, 1.43 s](screenshots/03-after-firewall-22-open-80-443-filtered.png)

| Port | Before | After | Why |
|---|---|---|---|
| 22 | open | open | allowed for `.101` |
| 80 | open | **filtered** | Apache still runs; the firewall discards the probe |
| 443 | closed | **filtered** | no RST leaves any more; the answer became silence |
| Scan time | 0.15 s | 1.43 s | silence costs the scanner timeouts |

Kali now presents the same face as the Windows VM did in Module 04: quiet.

(The commands were accidentally run twice, which duplicated the two rules. The chain was flushed with `sudo nft flush chain inet lab20 entrada` and the rules re-added once.)

## 5. The stateless trap

With only those rules, Kali tried to reach the internet:

```console
$ ping -c 2 8.8.8.8
2 packets transmitted, 0 received, 100% packet loss
```

![Stateless firewall: outbound ping gets no replies](screenshots/04-stateless-ping-out-100-percent-loss.png)

The ping left (outbound is not filtered), the replies came back, and the input chain dropped them: a reply from `8.8.8.8` is just "an inbound packet with no matching rule". This is the same side effect seen with the stateless ACL in LAB 07, where blocking one direction also killed the replies.

The fix is connection tracking, inserted at the **top** of the chain:

```console
$ sudo nft insert rule inet lab20 entrada ct state established,related accept
$ ping -c 2 8.8.8.8
2 packets transmitted, 2 received, 0% packet loss
```

![Stateful rule added: ping works, final ruleset](screenshots/05-stateful-rule-ping-works-final-ruleset.png)

This rule does **not** open port 80 to the Windows VM: a new SYN is state `new`, not `established`. It only admits packets belonging to conversations that were already allowed (Kali's own outbound traffic, or the permitted SSH session).

Final ruleset, evaluated top to bottom:

| # | Rule | Effect |
|---|---|---|
| 1 | `ct state established,related accept` | replies to known conversations |
| 2 | `iif "lo" accept` | Kali talking to itself |
| 3 | `ip saddr 192.168.56.101 tcp dport 22 accept` | SSH from the Windows VM only |
| — | `policy drop` | everything else, silently |

## 6. Turning drops into evidence

A logging rule at the **end** of the chain sees only what no rule accepted, which is exactly what is about to be dropped:

```console
$ sudo nft add rule inet lab20 entrada log prefix '"LAB20-DROP "' counter
```

Windows scanned again (`nmap -p 80,443 192.168.56.102`), then on Kali:

```console
$ sudo journalctl -k | grep LAB20-DROP | tail -4
$ sudo nft list ruleset
```

![Kernel log: four dropped SYNs with WINDOW=1024; counter 4 packets, 176 bytes](screenshots/06-drop-log-4-syn-window-1024-counter.png)

**Prediction asked:** how many packets for 2 ports? **Result:** `counter packets 4 bytes 176`.

| Number | Decomposed |
|---|---|
| **4 packets** | 2 ports × 2 attempts: Nmap re-probes a port that does not answer (source port 41304 in round 1, 41306 in round 2) |
| **176 bytes** | 4 × 44 bytes; 44 = 20 (IP) + 20 (TCP) + 4 (MSS option): a bare SYN |
| `WINDOW=1024` | The raw-SYN fingerprint from LAB 17, now visible in a defender's log |
| `TTL=53, 46, 56, 47` | A Windows host normally starts at 128 (LAB 17/18). Low and **varying** TTLs from a Windows MAC are consistent with packets crafted by a tool that randomises TTL, not with the OS stack |

Each log line records time, interface, source and destination MAC and IP, ports and flags: who tried what, when, and with what packet shape.

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | Default deny turned 80 (open) and 443 (closed) into filtered | The service still runs; reachability is what changed |
| 2 | Outbound ping lost 100 % under the stateless ruleset | Input filtering without state drops replies too |
| 3 | `ct state established,related` restored replies without opening ports | State distinguishes replies from new connection attempts |
| 4 | 4 dropped SYNs logged, 176 bytes | 2 ports × 2 probes × 44-byte SYNs |
| 5 | Logged SYNs: `WINDOW=1024`, TTL 46–56 from a Windows MAC | Consistent with Nmap raw SYN probes |

## 8. Why this matters for defence and DFIR

- **Default deny is the baseline**; everything reachable should be an explicit, named exception.
- **State is not optional.** A stateless filter either breaks replies or forces overly broad rules to compensate.
- **A drop log is evidence.** It records attempts that never reached any application and would leave no trace in service logs (LAB 17's SYN scan).
- **Packet shape betrays the tool.** Window size and TTL in a firewall log can separate a scanner from an ordinary client.
- **Volatility.** These rules and counters live in kernel memory: a reboot erases the firewall *and* its counters. Persisting the ruleset and shipping logs off the host is part of the design.

## 9. Lab state after this lab

- Kali: table `inet lab20` active (not persisted; gone on reboot; remove with `sudo nft delete table inet lab20`). `ssh` and `apache2` running.
- Windows VM: Nmap for Windows installed.

---

## 10. Verification Q&A

1. **Why did Kali's own outbound ping fail under the first (stateless) ruleset?**
   The echo replies come back inbound. With `policy drop` on input and no rule for them, the replies were dropped like any other unsolicited packet: 100 % loss.
2. **What does `ct state established,related accept` change?**
   It accepts packets that belong to, or are related to, connections Kali already has (the replies), without opening any port to new connections.
3. **Where do the 4 packets and 176 bytes in the drop counter come from?**
   2 ports (80, 443) × 2 probes each × 44-byte SYNs = 4 packets, 176 bytes.
4. **Why is the drop log evidence, and why is it fragile?**
   It records attempts that never reached any application, so no service log would show them. The ruleset and its counters live in kernel memory and are lost on reboot unless persisted and shipped off the host.

---

## 11. References

nftables wiki ("Simple ruleset for a workstation", "Matching connection tracking stateful metainformation", "Logging traffic") · NIST SP 800-41 Rev. 1 (Guidelines on Firewalls and Firewall Policy) · RFC 9293 (TCP).
