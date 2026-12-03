# Module 06 — DFIR Network Investigation

`Status: In progress`

## Scenario

A company has identified unusual network activity on one of its computers. Communication with unknown external infrastructure and possible data movement are suspected.

## Objective

Investigate the incident end to end: identify the hosts involved, analyse addresses, connections and services, analyse PCAPs, correlate Suricata alerts, build a timeline, identify IOCs, formulate hypotheses, and clearly separate evidence from assumptions.

## Planned deliverables

- `timeline.md`: UTC-normalised timeline of events
- `iocs.md`: indicators of compromise
- `final-report.md`: Executive Summary · Investigation Scope · Network Architecture · Evidence Collected · Technical Findings · Timeline of Events · Indicators of Compromise · Analysis and Interpretation · Limitations · Recommendations · Technical Reproducibility

## Labs

| Lab | Topic | Status |
|---|---|---|
| [**LAB 24 — Staging the Incident**](lab24-staging-the-incident/) | The incident produced on the lab VMs under a live sensor: delivery, jittered beacon (12 check-ins, 10–14 s), subnet scan, upload of a fake customer list hash-matched on both ends; 989 packets, 0 dropped, by two tools | ✅ Complete |
| **LAB 25 — Investigating from the Alert** | Alert → flow → packets → rebuilt file, separating evidence from assumption | ⬜ Planned |
| **LAB 26 — Timeline, IOCs and Final Report** | The three deliverables above | ⬜ Planned |
