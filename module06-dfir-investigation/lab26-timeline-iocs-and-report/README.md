# LAB 26 — Timeline, IOCs and Final Report

`Module 06 — DFIR Network Investigation` · `Date: 2026-12-03` · `Status: Complete`

The closing deliverables of the Module 06 case: what [LAB 25](../lab25-investigating-from-the-alert/) found, written up the way an incident responder hands it over.

| File | Content |
|---|---|
| [`final-report.md`](final-report.md) | Executive summary, scope, architecture, evidence, six technical findings, analysis (evidence vs assumption, ATT&CK mapping), limitations, recommendations, reproducibility commands |
| [`timeline.md`](timeline.md) | 23 events in UTC on a single reference clock, each with its source and whether it is evidence or ground truth only |
| [`iocs.md`](iocs.md) | Domain, server, URLs, User-Agent, behaviours, file hashes, and the rules that fired |

## How the report was built

- **One clock.** Every time comes from the sensor's capture clock. Host-side times (about 1 s ahead) appear only as corroboration.
- **Every finding points to evidence** (PCAP frames, `eve.json` events, rebuilt-file hashes) published in LAB 25.
- **Ground truth from LAB 24 is labelled as such**, so the report shows which conclusions a real defender could have reached and which needed knowledge only the attacker had.
- **Two plausible but false inferences** ("one implant did everything", "the server is nginx") are kept in the report as assumptions, with the reason the network evidence cannot settle them.

## Takeaways

- A report's value is in its **limits**: the sensor saw one host pair, no host evidence was collected, and that changes what "no other hosts affected" can mean.
- **Hashes at three points** turned "something was uploaded" into "this customer list left the workstation".
- **The wire shows what and from where, not which process.** The most natural story was the one the evidence could not confirm.
