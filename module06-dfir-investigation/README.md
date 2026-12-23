# Module 06 — DFIR Network Investigation

`Status: Complete`

## Scenario

A company has identified unusual network activity on one of its computers. Communication with unknown external infrastructure and possible data movement are suspected.

## Objective

Investigate the incident end to end: identify the hosts involved, analyse addresses, connections and services, analyse PCAPs, correlate Suricata alerts, build a timeline, identify IOCs, formulate hypotheses, and clearly separate evidence from assumptions.

## Deliverables

- [`timeline.md`](lab26-timeline-iocs-and-report/timeline.md): UTC-normalised timeline of events
- [`iocs.md`](lab26-timeline-iocs-and-report/iocs.md): indicators of compromise
- [`final-report.md`](lab26-timeline-iocs-and-report/final-report.md): Executive Summary · Investigation Scope · Network Architecture · Evidence Collected · Technical Findings · Timeline of Events · Indicators of Compromise · Analysis and Interpretation · Limitations · Recommendations · Technical Reproducibility · Chain of Custody
- [`chain-of-custody/`](lab26-timeline-iocs-and-report/chain-of-custody/): evidence inventory, custody and processing records, integrity manifest and open gaps, following [`POP-DFIR-001`](../methodology/chain-of-custody/POP-DFIR-001.md)

## Labs

| Lab | Topic | Status |
|---|---|---|
| [**LAB 24 — Staging the Incident**](lab24-staging-the-incident/) | The incident produced on the lab VMs under a live sensor: delivery, jittered beacon (12 check-ins, 10–14 s), subnet scan, upload of a fake customer list hash-matched on both ends; 989 packets, 0 dropped, by two tools | ✅ Complete |
| [**LAB 25 — Investigating from the Alert**](lab25-investigating-from-the-alert/) | 17 alerts decomposed (14 + 2 + 1); upload alert followed by `flow_id` to 149 kB out / 1.6 kB back; customer list rebuilt from the PCAP and hash-matched at source, wire and destination; victim hostname read from the beacon (correcting LAB 24); 10 statements labelled evidence vs assumption | ✅ Complete |
| [**LAB 26 — Timeline, IOCs and Final Report**](lab26-timeline-iocs-and-report/) | 23-event UTC timeline on one reference clock; IOC list with three file hashes; final report with six findings, ATT&CK mapping, two plausible-but-false inferences kept as assumptions, limitations and recommendations | ✅ Complete |
