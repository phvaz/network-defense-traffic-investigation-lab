# LAB 22 — Writing Detection Rules

`Module 05 — Network Defense` · `Suricata 8.0.8 · suricata -r · LAB 14 capture` · `Date: 2026-12-01` · `Status: Complete`

## Objective

LAB 21 used other people's rules and showed how they miss. Here the rules are written by hand and tested **offline**: Suricata re-reads the capture from LAB 14 (scan, beaconing and a 5 MB upload, all investigated manually in Wireshark) to check whether each rule finds on its own what the analyst found by eye.

1. Replay the LAB 14 capture against the full ET Open ruleset as a baseline.
2. Write three rules: PowerShell User-Agent, beacon rate, Nmap raw SYN.
3. Tune them until each pattern produces a small, readable number of alerts.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `lab22.rules` | The three rules in their final version |
| `screenshots/` | Each rule's run against the capture |

---

## 1. Setup

| Item | Value |
|---|---|
| Sensor | Kali Linux 2026.1, Suricata 8.0.8 |
| Evidence | `lab14-suspeito.pcap` from [LAB 14](../../module03-traffic-analysis/lab14-suspicious-patterns/): 2,368 packets, 5,290,240 bytes, 2026-11-26 21:02–21:18 UTC |
| What it contains | Kali `.102` SYN-scans Windows `.101` (2,000 SYNs); Windows sends 12 PowerShell beacons, 10 s apart, to Kali:8081; then one 5 MiB upload |

Every test uses the same command, changing only the rules file and output folder:

```console
$ sudo suricata -c /etc/suricata/suricata.yaml -r ~/lab14/lab14-suspeito.pcap -k none -S ~/lab22/minhas.rules -l ~/lab22/testeN [--runmode single]
```

| Option | Meaning |
|---|---|
| `-r <pcap>` | read a capture file instead of a live interface |
| `-S <file>` | load **only** this rules file (the 53,000 ET Open rules are skipped, so it starts in seconds) |
| `-l <dir>` | write logs to a separate folder, leaving the live sensor's logs untouched |
| `--runmode single` | one worker thread, packets processed strictly in capture order (see §4) |

## 2. Key concepts

| Term | Definition |
|---|---|
| **Offline replay** | Running an IDS over a stored PCAP: a rule can be tested against known evidence before it goes live |
| **Sticky buffer** (`http.user_agent`, `http.uri`) | Points the following `content` match at one parsed protocol field instead of the raw bytes |
| **`flow:established,to_server`** | Match only client-to-server traffic of an established TCP session |
| **`threshold`** | `type threshold`: alert every Nth match in the period. `type both`: alert once when N matches are reached, then stay silent for the rest of the period |
| **`sid` / `rev`** | Rule id (local rules use the 9,000,000+ range here) and its version number |
| **Alert fatigue** | So many alerts for one event that analysts stop reading them |

---

## 3. Baseline: 53,000 rules, no detection

```console
$ sudo suricata -c /etc/suricata/suricata.yaml -r ~/lab14/lab14-suspeito.pcap -k none -l ~/lab22/etopen
```

Two alert types came out, neither describing the attack:

| Alert | Count | Reading |
|---|---|---|
| `SURICATA TCPv4 invalid checksum` (2200074) | hundreds | Consistent with checksum offloading on the virtual NICs (the same reason live capture uses `-k none`), not with an attack |
| `ET INFO Python BaseHTTP ServerBanner` (2034635) | 13 | Kali's Python server announcing itself in replies; **13 = 12 beacons + 1 upload**. It saw every C2 conversation but flagged the server side, not the implant |

No alert for the scan (both hosts are inside `$HOME_NET`, the same gap as LAB 21), none for the PowerShell beacons, none for the upload.

## 4. Rule 1 — PowerShell User-Agent

```
alert http any any -> any any (msg:"LAB22 PowerShell User-Agent"; flow:established,to_server;
  http.user_agent; content:"PowerShell"; nocase; sid:9000001; rev:1;)
```

![Rule 1: 13 alerts, .101 to .102:8081](screenshots/01-own-rule-powershell-user-agent-13-alerts.png)

**13 alerts** = 12 beacons (source ports 49811–49823, every 10 s) + 1 upload (49828 at 21:18:11). Direction `.101 → .102`: the host running the script, which is the one to investigate.

HTTP was recognised on port 8081 without any port in the rule: Suricata identifies the protocol from the traffic itself.

The alerts were printed slightly out of time order (21:08:01 after 21:09:23): the default run mode used two worker threads (`W: 2`), each logging as it went.

**Limit:** the User-Agent is written by the client. Change one header and this rule goes blind.

## 5. Rule 2 — Beacon by rhythm, not by name

```
alert http any any -> any any (msg:"LAB22 Possible beacon: 5 HTTP requests in 60s"; flow:established,to_server;
  http.uri; content:"/"; threshold: type threshold, track by_src, count 5, seconds 60; sid:9000002; rev:1;)
```

The rule ignores content (every URI starts with `/`) and only counts requests per source.

![Rule 2: one alert with two workers, two alerts with --runmode single](screenshots/02-beacon-threshold-2-workers-vs-single.png)

| Run | Alerts | Observation |
|---|---|---|
| Default (2 workers) | **1**, at 21:08:01 (beacon **4**) | Impossible for a count of 5 in capture order |
| `--runmode single` | **2**, at 21:08:11 (beacon 5) and 21:09:13 (beacon 11) | Matches the expected count |

With two threads, each worker processes its own flows at its own pace, so a counter shared across flows sees them out of order. A stateless rule (rule 1) is unaffected; a counting rule is not. For offline tests of rate-based rules, a single thread gives reproducible numbers.

The two alerts, decomposed:

| Beacon | Time | Counter | Event |
|---|---|---|---|
| 1 | 21:07:31 | 1 | window opens (60 s, until 21:08:31) |
| 5 | 21:08:11 | 5 | **alert 1**; counter resets, window does not |
| 6 | 21:08:22 | 1 | still in first window |
| 7 | 21:08:32 | 1 | > 60 s after 21:07:31: new window opens |
| 11 | 21:09:13 | 5 | **alert 2** |
| 12 | 21:09:23 | 1 | never reaches 5 |
| upload | 21:18:11 | 1 | new window, alone |

12 beacons became 2 alerts. The rule would equally fire on a legitimate client polling an API every 10 s: rate alone is consistent with beaconing, it does not establish it.

## 6. Rule 3 — Nmap raw SYN, and alert fatigue

First version, no rate control:

```
alert tcp any any -> any any (msg:"LAB22 Nmap raw SYN window 1024"; flags:S; window:1024; sid:9000003; rev:1;)
```

`flags:S` = SYN only; `window:1024` = the raw-SYN fingerprint seen in LAB 17 and LAB 20. Result: **2,000 alerts**, one per probe. Correct, and useless to a human.

Second version, same match plus `threshold: type both, track by_src, count 20, seconds 60` (`rev:2`):

![Rule 3: 2000 alerts without threshold, 1 alert with threshold](screenshots/03-scan-rule-2000-alerts-then-threshold-1.png)

```
11/26/2026-21:02:16.593757 [**] [1:9000003:2] LAB22 Nmap raw SYN window 1024 [**] ... {TCP} 192.168.56.102:39742 -> 192.168.56.101:135
```

| Number | Decomposed |
|---|---|
| **2,000 → 1** | the whole 22-second scan (21:02:15–21:02:37) fits in one 60 s window |
| 21:02:16.59 | 1.1 s after the first SYN (21:02:15.49): the moment the 20th SYN arrived |
| port 135 | just the port of that 20th probe; Nmap randomises port order |

This rule is written with `any any -> any any`, so it fires for the internal scanner that ET Open's `$EXTERNAL_NET -> $HOME_NET` rule ignored in LAB 21.

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | ET Open on the LAB 14 capture: 0 alerts for scan, beacon or upload | A generic ruleset does not replace rules written for the environment |
| 2 | ET Open's only C2-related alert (13×) pointed at the server | The 13 conversations were seen; the alert framed them from the wrong side |
| 3 | Rule 1: 13 alerts | 12 beacons + 1 upload, all with a PowerShell User-Agent from `.101` |
| 4 | Rule 2: 1 alert (2 workers) vs 2 alerts (1 worker) | Counting rules depend on processing order; single-thread replay is reproducible |
| 5 | Rule 2 alerts at beacons 5 and 11 | `type threshold` resets the counter on alert but keeps the time window |
| 6 | Rule 3: 2,000 alerts, then 1 | Thresholding turns a per-packet match into a per-event alert |

## 8. Why this matters for defence and DFIR

- **Test rules against evidence you already understand.** A PCAP with a known answer turns rule writing into a measurable exercise: expected 13, got 13.
- **Content rules are precise but fragile**; behaviour rules (rate, fan-out) survive cosmetic changes but catch innocent look-alikes. Use both.
- **Tune for the reader.** An alert is for a human: 2,000 lines for one scan is a detection that will be ignored.
- **Know your engine.** Thread count changed a result. Document how a test was run, so the number can be reproduced.

## 9. Lab state after this lab

- Kali: rules in `~/lab22/minhas.rules` (copy in this folder as `lab22.rules`), test outputs in `~/lab22/teste1`–`teste5`. They are not loaded by the live sensor.
- Windows VM: unchanged.

---

## 10. Verification Q&A

1. **Why did rule 9000001 fire exactly 13 times on the LAB 14 capture?**
   Every request with a PowerShell User-Agent matched: 12 beacons plus the 1 upload.
2. **Why did the beacon rule give 1 alert with two worker threads and 2 with one?**
   A counting rule depends on the order in which packets are processed. With several workers the order can change between runs; `--runmode single` makes the test reproducible.
3. **How was the scan rule reduced from 2,000 alerts to 1?**
   By adding `threshold: type both, track by_src, count 20, seconds 60`: alert once per source per minute after 20 matching SYNs.
4. **Why write rules for the environment when ET Open has 53,000?**
   On this capture ET Open raised nothing useful for the scan, the beacon or the upload. Generic rules do not know what is normal or abnormal in a specific network.

---

## 11. References

Suricata User Guide ("Rules Format", "HTTP Keywords" (`http.user_agent`, `http.uri`), "Flow Keywords", "Thresholding") · Nmap Reference Guide, "TCP SYN scan" · MITRE ATT&CK T1071.001, T1046, T1041.
