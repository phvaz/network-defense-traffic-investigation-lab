# LAB 26 — Timeline, IOCs and Final Report

`Module 06 — DFIR Network Investigation` · `Date: 2026-12-03` · `Status: Complete`

The closing deliverables of the Module 06 case: what [LAB 25](../lab25-investigating-from-the-alert/) found, written up the way an incident responder hands it over.

| File | Content |
|---|---|
| [`final-report.pdf`](final-report.pdf) | The final report as a single PDF (report + timeline, IOCs and chain of custody as appendices), ready to hand over |
| [`final-report.md`](final-report.md) | Executive summary, scope, architecture, evidence, six technical findings, analysis (evidence vs assumption, ATT&CK mapping), limitations, recommendations, reproducibility commands |
| [`timeline.md`](timeline.md) | 23 events in UTC on a single reference clock, each with its source and whether it is evidence or ground truth only |
| [`iocs.md`](iocs.md) | Domain, server, URLs, User-Agent, behaviours, file hashes, and the rules that fired |
| [`chain-of-custody/`](chain-of-custody/) | Chain of custody annex, added on 2026-12-23: inventory of 12 items, individual and processing records, integrity manifest, and the gaps that remain open |

## How the report was built

- **One clock.** Every time comes from the sensor's capture clock. Host-side times (about 1 s ahead) appear only as corroboration.
- **Every finding points to evidence** (PCAP frames, `eve.json` events, rebuilt-file hashes) published in LAB 25.
- **Ground truth from LAB 24 is labelled as such**, so the report shows which conclusions a real defender could have reached and which needed knowledge only the attacker had.
- **Two plausible but false inferences** ("one implant did everything", "the server is nginx") are kept in the report as assumptions, with the reason the network evidence cannot settle them.

## Takeaways

- A report's value is in its **limits**: the sensor saw one host pair, no host evidence was collected, and that changes what "no other hosts affected" can mean.
- **Hashes at three points** turned "something was uploaded" into "this customer list left the workstation".
- **The wire shows what and from where, not which process.** The most natural story was the one the evidence could not confirm.

---

## Verification Q&A

1. **Why does the timeline use only the capture's clock?**
   Host and server logs differ by about 1 s and are truncated to whole seconds. One reference clock keeps the order of events defensible; host times appear only as corroboration.
2. **Why are some timeline events marked "ground truth only"?**
   They are known from staging the incident (LAB 24), not from the network evidence. Marking them shows what a real defender could and could not have concluded.
3. **Why keep two false inferences in the final report?**
   "One implant did everything" and "the server is nginx" are natural readings of the data that the evidence does not support. Recording them, with the reason, is part of calibrated reporting.

---

## References

NIST SP 800-61 (incident handling) · NIST SP 800-86 · RFC 3227 · ISO/IEC 27037 · ISO/IEC 27041 · ISO/IEC 27042 · ISO/IEC 27043 · MITRE ATT&CK.
