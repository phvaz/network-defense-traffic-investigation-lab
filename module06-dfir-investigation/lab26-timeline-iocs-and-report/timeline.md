# Timeline — Incident on `DESKTOP-2F965T3`, 2026-12-03

All times **UTC**. Reference clock: the sensor's capture clock (Kali, `lab24-incident.pcap`). Suricata and the attacker-server log ran on the same machine and share that clock. Victim-side times (from `Get-Date` on the Windows VM) ran about **1 s ahead** of the sensor and are listed only as corroboration, marked *host*.

**Sources:** **P** = PCAP · **S** = Suricata (`fast.log` / `eve.json`) · **L** = attacker-server log (ground truth from LAB 24, not available to a real defender) · **H** = victim host output (LAB 24)

| # | Time (UTC) | Event | Source | Type |
|---|---|---|---|---|
| 1 | 17:45:17.755 | First packet: `192.168.56.101:49891` opens TCP to `192.168.56.102:8080` | P | Evidence |
| 2 | 17:45:17.757 | `GET /static/update.ps1`, Host `update-cdn.example:8080`, User-Agent `WindowsPowerShell/5.1.19041.7844` | P | Evidence |
| 3 | 17:45:17.759 | **Alert** sid 9000001 PowerShell User-Agent | S | Evidence |
| 4 | 17:45:17.759 | Response `200`, `Server: nginx`, 114-byte script (SHA-256 `e710f307…b695`) | P, L | Evidence |
| 5 | 17:45:19 *(host)* | Script ran: `lab24 implant started` | H | Ground truth only |
| — | 17:45:18 → 17:52:46 | **7 min 28 s with no TCP traffic** (only one ARP exchange) | P | Evidence |
| 6 | 17:52:46.490 | Check-in 1: `GET /api/v1/ping?id=DESKTOP-2F965T3`, answer `sleep` | P, S, L | Evidence |
| 7 | 17:53:34.191 | Check-in 5; **alert** sid 9000002 (5 HTTP requests in 60 s) | P, S | Evidence |
| 8 | 17:54:42.258 | Check-in 11; **alert** sid 9000002 again | P, S | Evidence |
| 9 | 17:54:52.451 | Check-in 12 (last); 12 check-ins at 10.2–14.2 s intervals, each with alert sid 9000001 | P, S, L | Evidence |
| 10 | 17:55:51 *(host)* | Nmap started on the victim | H | Ground truth only |
| 11 | 17:55:53.126 | ARP sweep starts: 510 requests from `.101` for 254 addresses of `192.168.56.0/24` | P | Evidence |
| 12 | 17:55:57.231 | ARP sweep ends (4.1 s) | P | Evidence |
| 13 | 17:55:57.399 | 100 TCP SYNs to `.102` start (window 1024, TTL 37–46, source port 54716) | P | Evidence |
| 14 | 17:55:57.416 | **Alert** sid 9000003 Nmap raw SYN window 1024 | S | Evidence |
| 15 | 17:55:57.459 | Last SYN probe (100 probes in 60 ms); only 8080 answers SYN/ACK | P | Evidence |
| 16 | 17:55:58 *(host)* | Nmap finished: 3 hosts up | H | Ground truth only |
| 17 | 17:55:58 → 17:56:28.904 | Sensor retransmits the unanswered SYN/ACK 5 times (1, 2, 4, 8, 16 s): victim never answers | P | Evidence |
| — | 17:56:29 → 18:03:43 | **7 min 14 s with no TCP traffic** (only one ARP exchange) | P | Evidence |
| 18 | 18:03:42 *(host)* | `clientes-export.csv` created and hashed on the victim | H | Ground truth only |
| 19 | 18:03:43.076 | `192.168.56.101:49955` opens TCP to `.102:8080` (flow_id `2015679503187622`) | P, S | Evidence |
| 20 | 18:03:44.166 | `POST /api/v1/sync`, Content-Length 143,393; **alert** sid 9000001 | P, S | Evidence |
| 21 | 18:03:44.172 | Response `200` (3 bytes, `ok`) | P | Evidence |
| 22 | 18:03:44.237 | Flow ends: 149,292 B to server / 1,590 B to client. **Last packet of the capture** | P, S | Evidence |
| 23 | 18:03:44 | Server receives 143,393 B, SHA-256 `24164f92…647d` | L | Ground truth only |

**Total span on the wire:** 17:45:17.755 → 18:03:44.237 = **18 min 26.5 s** (`capinfos`: 1,106.48 s).

**Phases (network view):** delivery (1–4) → quiet 7.5 min → beaconing 2 min 6 s (6–9) → recon 4.1 s of ARP + 60 ms of SYNs (11–17) → quiet 7.2 min → exfiltration 1.2 s (19–22).
