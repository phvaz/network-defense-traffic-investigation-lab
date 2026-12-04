# LAB 23 — Alert Triage and PCAP Correlation

`Module 05 — Network Defense` · `Suricata 8.0.8 · eve.json · jq · tcpdump` · `Date: 2026-12-02` · `Status: Complete`

## Objective

An alert is one line saying "look here". Triage is pulling the thread behind it: **alert → flow → packets → conclusion**, and deciding whether the alert is true or false.

1. Turn one alert from [LAB 22](../lab22-writing-detection-rules/) into the full conversation it belongs to, using `eve.json` and `flow_id`.
2. Confirm that conversation in the original PCAP.
3. Produce a false positive on purpose and tune it away without blinding the rule.

## Repository contents

| Path | Content |
|---|---|
| `README.md` | This write-up |
| `tuning.config` | The suppression used in §6 |
| `screenshots/` | Alert-to-packets correlation; tuning before/after counts |

---

## 1. Setup

| Item | Value |
|---|---|
| Sensor | Kali Linux 2026.1, Suricata 8.0.8, rules from LAB 22 (`lab22.rules`) |
| Evidence | `lab14-suspeito.pcap` (LAB 14): scan, 12 PowerShell beacons, one 5 MiB upload |
| Tools | `jq` (JSON queries), `tcpdump -r` (read PCAP) |

```console
$ sudo suricata -c /etc/suricata/suricata.yaml -r ~/lab14/lab14-suspeito.pcap -k none -S ~/lab22/minhas.rules -l ~/lab23 --runmode single
```

## 2. Key concepts

| Term | Definition |
|---|---|
| **`eve.json`** | Suricata's structured log: one JSON event per line, of several types (alert, flow, http, fileinfo, stats) |
| **`flow_id`** | Number shared by every event of the same conversation; the key that joins an alert to its context |
| **`flow` event** | Conversation summary written when it ends: packets and bytes each way, start and end time |
| **True / false positive** | Alert on real malicious activity / alert on benign activity that matched the rule |
| **Suppression** | Silencing one rule for a given source or destination, kept outside the rule (`threshold-file`) |

---

## 3. What the sensor recorded

```console
$ jq -r .event_type ~/lab23/eve.json | sort | uniq -c
     16 alert
     14 fileinfo
   2013 flow
     13 http
      1 stats
```

| Count | Decomposed |
|---|---|
| 16 alert | 13 + 2 + 1 from LAB 22's three rules |
| 2,013 flow | 2,000 scan probes + 12 beacons + 1 upload: the same 2,013 TCP conversations counted in Wireshark in LAB 14 |
| 13 http | 12 beacon requests + 1 upload |

`fast.log` was 2.7 KB, `eve.json` 1.1 MB: the alert line is a pointer, the context is elsewhere.

A first attempt ran Suricata twice into the same folder and every number came out doubled: Suricata **appends** to existing logs. The folder was wiped and the run repeated once, so each output corresponds to exactly one processing of the evidence.

## 4. Pulling the thread: one alert

The alert chosen was the most consequential one, source port 49828 at 21:18:

```console
$ jq -c 'select(.event_type=="alert" and .src_port==49828) | {timestamp, flow_id, sid: .alert.signature_id, msg: .alert.signature}' ~/lab23/eve.json
{"timestamp":"2026-11-26T21:18:11.859508+0000","flow_id":43893521365063,"sid":9000001,"msg":"LAB22 PowerShell User-Agent"}
```

Every event carrying that `flow_id`:

![All events of flow 43893521365063, packet count 240 and first three packets in the PCAP](screenshots/01-alert-flow-id-to-packets-240.png)

| Event | Content | Reading |
|---|---|---|
| alert | sid 9000001 | the starting point |
| http | `POST /upload`, status **200**, response length 3 | the upload was accepted by the server |
| fileinfo | `/upload`, size **102,400**, `TRUNCATED` | Suricata kept only the first 100 KiB of the request body; inspection is limited, not exhaustive |
| fileinfo | `/upload`, size 3, `CLOSED` | the server's short reply |
| flow | 134 pkts / **5,156,951 B** to server; 106 pkts / 6,129 B to client; **21:17:28.862 → 21:18:12.341** | the whole conversation |

Two triage points:

- **Alert time is not activity time.** The alert is stamped 21:18:11; the conversation started 43 s earlier (21:17:28). A timeline built from alert timestamps alone would place the start of the exfiltration wrong.
- **Bytes on the wire < file size.** 5,156,951 bytes recorded towards the server, against a 5,242,880-byte file whose hash was verified on both ends in LAB 14. Fewer bytes than the payload is consistent with the capture gap documented in LAB 14 (packets the capture missed, not data the transfer lost): after TCP reassembly the capture holds 5,149,685 of the 5,243,125 request bytes (headers + file), exactly 93,440 short, the size of that one unrecovered gap.

## 5. From flow to packets

```console
$ tcpdump -nn -r ~/lab14/lab14-suspeito.pcap 'tcp port 49828' | wc -l
240
$ tcpdump -nn -r ~/lab14/lab14-suspeito.pcap 'tcp port 49828' | head -3
21:17:28.862187 IP 192.168.56.101.49828 > 192.168.56.102.8081: Flags [S], ...
21:17:28.862243 IP 192.168.56.102.8081 > 192.168.56.101.49828: Flags [S.], ...
21:17:28.862933 IP 192.168.56.101.49828 > 192.168.56.102.8081: Flags [.], ack 1, ...
```

**240 = 134 + 106**, and the SYN's timestamp equals the flow `start` to the microsecond. The IDS view and the raw evidence agree: the alert can now be stated with the packets behind it.

## 6. A false positive, on purpose

Rule 9000002 counts HTTP requests per source (5 in 60 s). An innocent workload was recorded on Kali's loopback: a local web server and an administrator reloading its page 6 times, once per second.

```console
$ tcpdump -nn -A -r ~/lab23/benigno.pcap | grep -c "GET / HTTP"
6
$ sudo suricata ... -r ~/lab23/benigno.pcap ... -l ~/lab23/benigno --runmode single
12/02/2026-14:31:14.706930 [**] [1:9000002:1] LAB22 Possible beacon: 5 HTTP requests in 60s [**] ... {TCP} 127.0.0.1:58570 -> 127.0.0.1:8000
```

One alert. Rules 1 and 3 stayed silent (no PowerShell, no Nmap). Triage marks it **false positive**: source is the host itself, the client is `curl`, the page says `ok`. The rule cannot know any of that; it only counts.

(The first attempt to count the requests returned 0: `tcpdump` labels HTTP only on port 80, so `grep "HTTP: GET"` found nothing on port 8000. Counting the payload text with `-A` gave the correct 6.)

### Tuning without blinding

Deleting the rule would lose the true positive in LAB 14. Instead, a suppression for that one source, in a separate file:

```console
$ echo 'suppress gen_id 1, sig_id 9000002, track by_src, ip 127.0.0.1' > ~/lab23/tuning.config
$ sudo suricata ... -r ~/lab23/benigno.pcap ...        --set threshold-file=/home/kali/lab23/tuning.config
$ sudo suricata ... -r ~/lab14/lab14-suspeito.pcap ... --set threshold-file=/home/kali/lab23/tuning.config
$ wc -l ~/lab23/benigno/fast.log ~/lab23/benigno2/fast.log ~/lab23/fast.log ~/lab23/lab14-tuned/fast.log
```

![Alert counts: benign 1 then 0; LAB 14 16 then 16](screenshots/02-tuning-suppress-benign-1-to-0-lab14-16-to-16.png)

| Evidence | Before tuning | After tuning |
|---|---|---|
| Benign reloads | 1 | **0** |
| LAB 14 attack | 16 | **16** |

The false positive is gone and every true positive survived. A tuning change is only validated when it is re-tested against known-bad evidence as well as known-good.

---

## 7. Findings

| # | Observed fact | Interpretation |
|---|---|---|
| 1 | 2,013 flow events | Matches LAB 14's 2,013 TCP conversations (2,000 + 12 + 1) |
| 2 | Alert 21:18:11, flow start 21:17:28 | Alert time marks detection, not the start of the activity |
| 3 | `POST /upload` → 200 | Consistent with a completed upload accepted by the server |
| 4 | fileinfo 102,400 B `TRUNCATED` for a 5 MiB body | The sensor inspected only the start of the body |
| 5 | 240 packets in PCAP = 134 + 106 in flow; SYN time = flow start | IDS records and raw packets agree |
| 6 | Benign reloads: 1 alert from rule 9000002 | Rate-only rules match innocent repetition |
| 7 | Suppression by source: benign 1 → 0, LAB 14 16 → 16 | Narrow tuning removed the false positive without losing detections |

## 8. Why this matters for defence and DFIR

- **An alert is a pointer.** The conclusion comes from the flow, the protocol records and the packets behind it.
- **`flow_id` is the join key** between detection and evidence; without it, correlation falls back to guessing by time and port.
- **Know what the sensor did not see.** Truncated bodies and capture gaps limit what can be stated.
- **Tune narrowly and re-test both ways.** Suppress a known source rather than weaken the rule, then re-run known-bad evidence to confirm nothing was lost.
- **Keep runs clean.** Appending logs silently doubled every count; one run per output folder keeps numbers defensible.

## 9. Lab state after this lab

- Kali: outputs in `~/lab23/` (`eve.json`, `benigno.pcap`, `tuning.config`, test folders). Local test web server and `tcpdump` stopped. Live Suricata not running.
- Windows VM: unchanged (not used in this lab).

---

## 10. Verification Q&A

1. **What links an alert to its packets?**
   The `flow_id`: the alert, the `http`, `fileinfo` and `flow` events in `eve.json` share it. The flow's 5-tuple and start time then select the same 240 packets in the PCAP.
2. **Why is the alert 43 s later than the start of the upload?**
   The rule fires on the HTTP request headers, and the client opened the connection 43 s before sending them. Alert time marks detection, not the start of the activity.
3. **What does `TRUNCATED` at 102,400 bytes in `fileinfo` mean?**
   The sensor inspected only the start of the 5 MiB body. The file's full content cannot be taken from that record.
4. **How was the false positive removed without losing detections?**
   A suppression for the benign source only, then both re-tests: benign traffic 1 → 0 alerts, the LAB 14 evidence still 16 → 16.

---

## 11. References

Suricata User Guide ("Eve JSON Output", "Global-Thresholds" (suppress)) · NIST SP 800-61 (incident handling, detection and analysis) · NIST SP 800-92 (log management) · RFC 3227.
