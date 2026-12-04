# LAB 25 — Investigating from the Alert

`Module 06 — DFIR Network Investigation` · `Suricata eve.json / fast.log · tshark · Wireshark Export Objects` · `Date: 2026-12-03` · `Status: Complete`

## Objective

Investigate the incident staged in [LAB 24](../lab24-staging-the-incident/) the way an analyst receives it: **starting from the sensor's alerts**, then following each one to its flow, its packets, and finally the file that left the network. Every conclusion is graded against LAB 24's ground truth, and each one is labelled as **evidence** (seen in the data) or **assumption** (inferred).

*This investigation was carried out with AI assistance at the author's request, from the evidence staged in LAB 24.*

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `evidence/lab24-incident.pcap` | Full capture from LAB 24 (989 packets, lab-only addresses and VirtualBox MACs) |
| `evidence/lab24-fast.log` | Suricata's one-line alerts (17) |
| `evidence/lab24-eve-no-stats.json` | Suricata's structured log: alert, flow, http and fileinfo events (the 156 periodic `stats` events removed) |
| `evidence/SHA256SUMS` | SHA-256 of the three files |

The PCAP's hash, `d789b888…03cb`, is the one taken on Kali in LAB 24 right after `tcpdump` exited; it was verified again (`sha256sum -c`: OK) after the copy to the analysis machine.

---

## 1. Step 1 — The alerts

`fast.log` holds **17 alerts**, all from the three LAB 22 rules, all from `192.168.56.101` to `192.168.56.102`:

| Rule | Alerts | When (UTC) |
|---|---|---|
| 9000001 PowerShell User-Agent | **14** | 17:45:17, then 12 between 17:52:46 and 17:54:52, then 18:03:44 |
| 9000002 Possible beacon (5 HTTP requests in 60 s) | **2** | 17:53:34, 17:54:42 |
| 9000003 Nmap raw SYN window 1024 | **1** | 17:55:57 |

**Decomposing the numbers.**

- **14 = 1 + 12 + 1.** Every HTTP request carried the PowerShell User-Agent: one before the burst, twelve in a regular burst, one ~9 minutes later. From the alerts alone that already reads as *download → periodic check-ins → one more request*.
- **2 beacon alerts for 12 check-ins.** The rule is `threshold: type threshold, count 5, seconds 60`, and the window starts at the first request it counts:
  - window 1 opens 17:52:46; the 5th request (17:53:34) fires alert 1; the 6th (17:53:44) lands in the same window and starts a new count; the window expires at 17:53:46;
  - window 2 opens with the 7th (17:53:56); the 11th (17:54:42) is its 5th, which fires alert 2;
  - the 12th (17:54:52) is alone in window 3, and nothing follows.
  The 17:45:17 request is 7.5 minutes earlier, outside any window.
- **1 Nmap alert for 100 probes.** The rule uses `type both, count 20, seconds 60`: one alert per minute once 20 probes are seen. The alert (17:55:57.416) is stamped about 17 ms after the first probe (17:55:57.399), around the 20th.

## 2. Step 2 — Alert → flow (`flow_id`)

The most serious alert is the last one: a PowerShell request **after** the beacon stopped. Its `flow_id` is `2015679503187622`. The other events with the same `flow_id` (from `eve.json`):

| Event | Content |
|---|---|
| `http` | `POST /api/v1/sync`, Host `update-cdn.example:8080`, Content-Type `application/x-www-form-urlencoded`, status **200**, response length 3 |
| `flow` | 104 packets / **149,292 bytes to the server**, 27 packets / **1,590 bytes back**; 18:03:43.076 → 18:03:44.237 |

To-server vs to-client is **≈ 94 : 1**. A workstation normally downloads more than it uploads; this conversation is almost entirely outbound, which is the exfiltration shape seen in LAB 14 (5 MB out, 6 kB back).

The alert time (18:03:44.167) is **1.09 s after** the flow started (18:03:43.076): the TCP handshake completed at once, then the client sat idle for about a second before sending the request headers. The alert fires on the headers, not on the connection.

`eve.json` also holds **114 flows** in total: 14 HTTP conversations to 8080, plus 100 one-shot TCP flows from source port 54716 (99 `closed`, plus the probe to 8080, still `new` at shutdown): 14 + 100 = 114.

## 3. Step 3 — Flow → packets

`tshark -q -z io,phs` on the PCAP: **466 TCP + 523 ARP = 989 frames**, no UDP at all. That means **no DNS query** for `update-cdn.example` ever crossed the wire.

**HTTP requests (all 14):**

```console
$ tshark -r lab24-incident.pcap -Y http.request -T fields -e frame.time -e tcp.srcport -e http.request.method -e http.host -e http.request.uri
17:45:17.757  49891  GET   update-cdn.example:8080  /static/update.ps1
17:52:46.490  49896  GET   update-cdn.example:8080  /api/v1/ping?id=DESKTOP-2F965T3
   … 10 more, same URI …
17:54:52.451  49907  GET   update-cdn.example:8080  /api/v1/ping?id=DESKTOP-2F965T3
18:03:44.170  49955  POST  update-cdn.example:8080  /api/v1/sync   (Content-Length 143393)
```

User-Agent on all 14: `Mozilla/5.0 (Windows NT; Windows NT 10.0; pt-BR) WindowsPowerShell/5.1.19041.7844`. Server header on all 14 responses: `nginx`.

**The beacon URL names the machine.** `id=DESKTOP-2F965T3` is the victim's computer name (`$env:COMPUTERNAME`), sent in clear text twelve times. This **corrects LAB 24**, whose write-up had called the victim `NEXCHAIN-WS01`: that string is the Windows **user profile** shown in the PowerShell prompt (`C:\Users\NEXCHAIN-WS01`), not the hostname. The packets settled a detail the person staging the incident had got wrong; LAB 24 has been fixed with a note.

**Beacon spacing on the wire:** 11.2, 12.2, 14.2, 10.2, 10.2, 12.2, 10.2, 13.2, 11.2, 11.2, 10.2 s. Each gap = 10 s sleep + 0–4 s random jitter + ~0.2 s for the request itself. Every conversation is identical in size (10 packets, 405 B out / 498 B back), and every response body is the same 6 bytes (`sleep\n`, SHA-256 `9fee736a…cbad` twelve times).

**The scan, in two phases:**

| Phase | Packets | Time (UTC) | What it is |
|---|---|---|---|
| ARP sweep | **510** ARP requests for **254** distinct addresses (each asked about twice) | 17:55:53.13 → 17:55:57.23 (4.1 s) | Nmap's host discovery on the local subnet; broadcasts reach Kali, so the whole sweep is visible |
| SYN probes | **100** SYNs to Kali, all window **1024**, TTL **37–59** (randomised) | 17:55:57.399 → 17:55:57.459 (60 ms) | `--top-ports 100` against the one host whose unicast Kali can see |

Compare with the victim's own PowerShell traffic: TTL **128**, window **64240**. The scan packets do not look like the operating system's own TCP stack (LAB 17/20 fingerprint), yet they come from the same IP.

**A side effect worth reading:** the probe to 8080 got a SYN/ACK from Kali, and Kali then **retransmitted that SYN/ACK five times**, at +1, +2, +4, +8 and +16 s (17:55:57.41 → 17:56:28.90, the 31.5 s "duration" of that flow). Nobody answered. Nmap's raw SYN bypasses Windows' TCP stack, so Windows did not expect the SYN/ACK. No RST came back, which is consistent with its firewall dropping the SYN/ACK silently. The five retransmissions are the only "retransmissions" in the whole capture.

## 4. Step 4 — Packets → files (Export Objects)

```console
$ tshark -r lab24-incident.pcap -q --export-objects http,obj
$ sha256sum obj/update.ps1 obj/sync
e710f30716eff861a579d4ee61ea1fdedbe6daecefb1a8485989dfb22253b695  obj/update.ps1
24164f9291798f00762d1f3fdaf1e356e871149a6d59582af74a5c5f03a9647d  obj/sync
```

| Object rebuilt from the PCAP | Size | Matches |
|---|---|---|
| `update.ps1` (download, 17:45:17) | 114 B | the script the server sent (LAB 24 server log) |
| POST body of `/api/v1/sync` (18:03:44) | **143,393 B** | the hash the victim computed **before** sending, and the hash the server computed **after** receiving |

The uploaded file was rebuilt byte for byte **from the network capture alone**, and its first line, `1,cliente1,cliente1@acme.example,61664`, shows it is a customer list. Three independent hashes (source, wire, destination) agree. Unlike LAB 14, no segment was missing (0 lost-segment flags), because the upload was about 37× smaller.

## 5. Step 5 — The `intranet.acme.lab` clue

During the scan, Nmap on the victim called `192.168.56.102` **`intranet.acme.lab`**. That name appears **nowhere** in the network evidence: not in the PCAP (string search: 0 hits), not in `eve.json`. Nmap's reverse lookup was answered on the host, without a packet.

The explanation is outside the network data: LAB 13 had added `192.168.56.102 intranet.acme.lab` to the same VM's `hosts` file, and LAB 24 added `update-cdn.example` for the same IP. The reverse lookup returns the first matching line. **The network sensor cannot see this; only host evidence (the `hosts` file itself) can.** It is recorded as an open question for the report, not as a network finding.

## 6. Evidence vs assumption

| # | Statement | Type | Basis | Matches LAB 24? |
|---|---|---|---|---|
| 1 | `192.168.56.101` downloaded a 114-byte PowerShell script from `update-cdn.example:8080` at 17:45:17 | **Evidence** | HTTP request + rebuilt object + hash | ✅ |
| 2 | The script was executed on the host | **Assumption** | Consistent with check-ins starting later, but nothing on the wire shows execution | ✅ (true, but not provable from the network) |
| 3 | The host checked in 12 times at 10–14 s intervals, sending its hostname | **Evidence** | 12 identical requests, timing, URI | ✅ |
| 4 | The check-ins come from the downloaded script | **Assumption** | Same User-Agent and host, but 7.5 min gap; network data cannot link the two processes | ❌ (in LAB 24 they were separate commands typed by hand) |
| 5 | The same host scanned the /24 at 17:55:53–57 | **Evidence** | 510 ARP from `.101`; 100 SYNs with Nmap fingerprint | ✅ |
| 6 | The scan was run by the implant | **Assumption** | Same source IP and time window only | ❌ (same as #4) |
| 7 | A 143,393-byte customer list left the host at 18:03:44 | **Evidence** | POST body rebuilt, hash-matched to source and destination | ✅ |
| 8 | `update-cdn.example` was resolved via the `hosts` file | **Assumption** | No DNS on the wire is **consistent with** local resolution, but also with a cached answer or a different resolver path not captured | ✅ |
| 9 | The server is nginx | **Not supported** | `Server: nginx` is a self-declared header, easily faked | ❌ (it is a Python script that lies) |
| 10 | The victim is called `NEXCHAIN-WS01` | **Refuted** | The beacon says `DESKTOP-2F965T3` | ❌ (LAB 24 error, corrected) |

Two of the "❌" rows are the investigation working: network data showed *what* happened and *from which IP*, but it cannot show *which process* did it. Rows 4 and 6 are exactly the kind of link an analyst is tempted to draw and must label as an assumption.

## 7. Limitations

- **One vantage point.** Kali is both sensor and attacker server, so it sees all victim ↔ attacker traffic but only broadcasts from the victim's scan of other hosts.
- **No host evidence.** Process names, the `hosts` file, the files in `%TEMP%` and `Documents`, PowerShell logs: all would answer rows 2, 4, 6 and 8, and none were collected.
- **Clock.** All times here come from Kali's capture clock; the victim's clock appeared about 1 s ahead in LAB 24, so host-side timestamps must be shifted before they are merged into the timeline.
- **Rule coverage.** Only the three LAB 22 rules ran. ET Open was not loaded live, so "no other alerts" means "nothing else these three rules look for".

## 8. Takeaways

- **Alert counts are a summary of the rule as much as of the traffic**: 12 check-ins became 2 alerts because of the threshold window, and 100 probes became 1.
- **`flow_id` turns one line into a story**: the last alert led to 149 kB out / 1.6 kB back in one conversation.
- **Hashes at three points** (source, wire, destination) are what make "this file left" defensible.
- **The wire shows what and from where, not who or which process.** Labelling assumptions is what kept two plausible but wrong links (rows 4, 6) out of the findings.
- **The investigation corrected the person who staged it**: the hostname came from the evidence, not from memory.

---

## 9. Verification Q&A

1. **Why 2 beacon alerts for 12 check-ins?**
   The rule alerts on the 5th request in a 60 s window and then starts counting again. The 12 requests fell into windows that reached 5 twice (alerts at 17:53:34 and 17:54:42).
2. **How was the uploaded file shown to be the customer list?**
   It was rebuilt from the PCAP with Export Objects, and its SHA-256 matched the hash taken on the victim before sending and on the server after receiving.
3. **Why does `intranet.acme.lab` not appear anywhere in the network evidence?**
   Nmap's reverse lookup was answered from the victim's `hosts` file, with no packet on the wire. Only host evidence can show it.
4. **Why are rows 4 and 6 of the evidence table assumptions?**
   Same host and same User-Agent are consistent with one implant doing everything, but the network cannot show which process sent a packet. In LAB 24 they were in fact separate commands.

---

## 10. References

Suricata User Guide ("Eve JSON Output", "Thresholding") · Wireshark User's Guide ("Export Objects") · NIST SP 800-61 · NIST SP 800-86 (integrating forensic techniques into incident response) · RFC 3227 · MITRE ATT&CK.

---

**Next:** LAB 26 — the deliverables: `timeline.md`, `iocs.md` and `final-report.md`.
