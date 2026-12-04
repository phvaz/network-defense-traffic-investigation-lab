# LAB 21 — Suricata: First Alerts

`Module 05 — Network Defense` · `Suricata 8.0.8 · ET Open · nmap (Windows)` · `Date: 2026-12-01` · `Status: Complete`

## Objective

LAB 20 put a firewall on Kali, which only sees what is addressed to Kali and only logs what it drops. An **IDS** watches the wire and matches traffic against signatures.

1. Install Suricata on Kali with the free Emerging Threats (ET Open) ruleset.
2. Scan Kali from the Windows VM and expect an alert.
3. When the alert does not come, find out why, and fix it.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `screenshots/` | `fast.log` with the DHCP hostname alerts and the Nmap scan alert |

---

## 1. Setup

| Role | Machine | Address |
|---|---|---|
| Attacker | Windows 10 VM, Nmap 7.993 for Windows + Npcap 1.90 | `192.168.56.101` |
| Defender / sensor | Kali Linux 2026.1, Suricata 8.0.8 listening on `eth1` (host-only) | `192.168.56.102` |
| DHCP server | VirtualBox host-only DHCP | `192.168.56.100` |

The nftables table from LAB 20 was gone after a reboot (rules are volatile), so Kali was reachable again.

## 2. Key concepts

| Term | Definition |
|---|---|
| **IDS** | Intrusion Detection System: copies and inspects traffic, raises alerts, blocks nothing |
| **Signature (rule)** | A pattern plus metadata: `action proto src_ip src_port -> dst_ip dst_port (options; sid:N;)` |
| **ET Open** | Free community ruleset from Emerging Threats, fetched with `suricata-update` |
| **`sid`** | Unique rule id; the number used to enable, disable or look up a rule |
| **`$HOME_NET` / `$EXTERNAL_NET`** | Address groups in `suricata.yaml`: "ours" and "not ours". Rules use them to state direction |
| **`threshold`** | Rate limit inside a rule: alert at most N times per period |
| **`fast.log`** | One line per alert: time, `[gid:sid:rev]`, message, classification, priority, protocol, source → destination |

---

## 3. Install and load the rules

```console
$ suricata -V
This is Suricata version 8.0.8 RELEASE
$ sudo suricata-update
$ grep -c "^alert" /var/lib/suricata/rules/suricata.rules
53608
```

| Number | Meaning |
|---|---|
| 69,586 | rules in the downloaded ET Open set |
| 53,609 | enabled by `suricata-update` (the rest are shipped commented out) |
| 53,608 | lines starting with `alert` in the merged file (one fewer than the enabled count; not investigated) |
| 36 s | time for `suricata -T` to load and check them all |

Suricata was then run in the foreground on the host-only interface, with alerts followed in a second terminal:

```console
$ sudo suricata -c /etc/suricata/suricata.yaml -i eth1 -k none
$ sudo tail -f /var/log/suricata/fast.log
```

`-k none` disables checksum validation, because VirtualBox offloads checksums and captured packets would otherwise look corrupt.

## 4. First alert nobody asked for

Before any scan, `fast.log` already had an alert:

```
ET INFO Possible Kali Linux hostname in DHCP Request Packet  [1:2022973:1]
Potential Corporate Privacy Violation  [Priority: 1]  {UDP} 192.168.56.102:68 -> 192.168.56.100:67
```

Kali's DHCP client sends its hostname (`kali`) when renewing its lease. It repeated at 18:57:30, 19:07:30 and 19:17:42, roughly every 10 minutes, which is consistent with periodic lease renewal. The **sensor host itself** generated the highest-priority alert of the lab: a reminder that tools announce themselves.

## 5. The scan that raised nothing

**Prediction:** a full Nmap SYN scan of 1000 ports should light up the log. From Windows (as Administrator):

```powershell
nmap 192.168.56.102
```

**Result:** no scan alert at all. Two causes, found one after the other.

### 5.1 The rule was disabled

```console
$ grep -i nmap /var/lib/suricata/rules/suricata.rules | grep -c "^alert"
23
$ grep -i nmap /var/lib/suricata/rules/suricata.rules | grep -c "^# alert"
17
```

The rule matching LAB 17's raw-SYN fingerprint, sid **2009582** `ET SCAN NMAP -sS window 1024`, was among the 17 shipped commented out (metadata: confidence Low, signature severity Informational). Disabled rules are a deliberate choice by the ruleset authors, to limit noise.

It was enabled through `suricata-update`'s own configuration, so it survives the next rule update:

```console
$ echo "2009582" | sudo tee /etc/suricata/enable.conf
$ sudo suricata-update
```

Enabled rules went from 53,609 to **53,610**.

### 5.2 The rule looked the other way

The scan was repeated. Still nothing. The rule (excerpt) reads:

```
alert tcp $EXTERNAL_NET any -> $HOME_NET any (msg:"ET SCAN NMAP -sS window 1024"; ... window:1024; ...
  threshold: type both, track by_dst, count 1, seconds 60; sid:2009582; rev:3;)
```

Default `HOME_NET` covers private ranges (`192.168.0.0/16`, `10.0.0.0/8`, `172.16.0.0/12`) and `EXTERNAL_NET` is `!$HOME_NET`. The attacker at `192.168.56.101` is therefore **inside** `HOME_NET`, so the source never matched `$EXTERNAL_NET`. The rule was written to catch scans from the internet, not lateral scanning between internal hosts.

For the lab, Suricata was restarted with the external group widened to anything:

```console
$ sudo suricata -c /etc/suricata/suricata.yaml -i eth1 -k none --set vars.address-groups.EXTERNAL_NET=any
```

## 6. The alert

Same scan from Windows:

![fast.log: three DHCP hostname alerts and one ET SCAN NMAP -sS window 1024 alert](screenshots/01-fastlog-dhcp-hostname-and-nmap-window-1024-alert.png)

```
12/01/2026-19:21:31.079986 [**] [1:2009582:3] ET SCAN NMAP -sS window 1024 [**]
[Classification: Attempted Information Leak] [Priority: 2] {TCP} 192.168.56.101:33967 -> 192.168.56.102:53
```

*(Two unrelated `SURICATA Ethertype unknown` decoder alerts, triggered by the host's LLDP frames, were cut from the screenshot because their raw payload carries the host machine's name.)*

| Field | Reading |
|---|---|
| `1:2009582:3` | generator 1 (rules engine), sid 2009582, revision 3 |
| `Priority: 2` | lower than the DHCP hostname alert (1); a scan is reconnaissance, not compromise |
| `.101:33967 -> .102:53` | the first SYN that matched. Port 53 is not special: Nmap shuffles port order |
| **1 alert** | for about 1000 SYNs. The `threshold` (`count 1, seconds 60, track by_dst`) allows one alert per destination per minute |

The single line is consistent with an Nmap raw SYN scan from `192.168.56.101`. It does not show which ports were probed or which answered; that needs the packets (LAB 23).

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | 53,609 of 69,586 ET Open rules enabled by default | A ruleset is a curated subset; "installed" ≠ "watching for everything" |
| 2 | DHCP hostname alert from Kali every ~10 min | Lease renewals leak the hostname; the sensor itself is noisy |
| 3 | First scan: no alert | sid 2009582 shipped disabled |
| 4 | Enabled, second scan: still no alert | Rule direction `$EXTERNAL_NET -> $HOME_NET`; the attacker was inside `HOME_NET` |
| 5 | `EXTERNAL_NET=any`: 1 alert for ~1000 SYNs | Threshold of one alert per destination per minute |
| 6 | Both VMs were rebooted mid-lab: the rules and `enable.conf` survived, the hand-started Suricata did not | Files persist; a process (and any `--set` given to it) must be started again |

## 8. Why this matters for defence and DFIR

- **Silence is not absence.** No alert can mean no attack, a disabled rule, or a rule whose address groups do not fit the network.
- **Lateral movement is easy to miss.** Many signatures assume the threat is outside; an internal host scanning its neighbours falls in the gap unless `HOME_NET`/`EXTERNAL_NET` are tuned.
- **Know your rule, not only the message.** Reading the header and `threshold` explained both the miss and the single alert.
- **Thresholds trade detail for volume.** One line says "a scan happened"; counting ports and answers needs the PCAP.
- **Change rules the durable way** (`enable.conf` + `suricata-update`), not by editing the generated file, which the next update overwrites.

## 9. Lab state after this lab

- Kali: Suricata 8.0.8, ET Open rules, `/etc/suricata/enable.conf` enabling sid 2009582. Suricata was run manually in the foreground; stop it with `Ctrl+C`.
- Windows VM: unchanged.

---

## 10. Verification Q&A

1. **Why did the first scan raise no alert?**
   The ET Open rule for it (sid 2009582) ships disabled. Installed rules are not all active rules.
2. **Why was there still no alert after enabling it?**
   The rule matches `$EXTERNAL_NET -> $HOME_NET`. The scanner was inside `HOME_NET`, so the rule did not apply. Setting `EXTERNAL_NET` to `any` made it fire.
3. **Why one alert for about 1,000 SYNs?**
   The rule's `threshold` limits it to one alert per destination per minute. The alert says "a scan happened"; the detail is in the PCAP.
4. **Why enable the rule in `enable.conf` instead of editing the rules file?**
   `suricata-update` regenerates the rules file and would overwrite a manual edit. `enable.conf` survives updates.

---

## 11. References

Suricata User Guide ("Rules Format", "Thresholding", "Rule Management with suricata-update", "Eve JSON Output") · Emerging Threats Open ruleset documentation · MITRE ATT&CK T1046.
