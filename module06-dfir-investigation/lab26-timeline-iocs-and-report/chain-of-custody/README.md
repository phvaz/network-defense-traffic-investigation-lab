# Chain of Custody Annex: Module 06

`Case NDTIL-M06` · `Labs 24, 25 and 26` · `Formalised on 2026-12-23` · `Procedure:` [`POP-DFIR-001`](../../../methodology/chain-of-custody/POP-DFIR-001.md)

**This annex was written 20 days after the incident.** It separates what was recorded at the time from what was reconstructed later. What was not recorded is listed as a gap, not filled in.

- **[C]** recorded at the time (2026-12-01 to 2026-12-04)
- **[R]** reconstructed or checked on 2026-12-23
- **GAP** not recorded

The records were compiled with an AI assistant (Claude) from the published repository. The original files on the lab VMs were **not accessed**. Review by Paulo Vaz: pending.

## 1. Result

- The published copies of the capture and both Suricata logs still match the hashes recorded on 2026-12-03.
- The script and the customer list were extracted again from the capture, and their hashes match those recorded on 2026-12-03.
- The main break in traceability is **EVD-003**, the original `eve.json`: no hash was recorded before it was filtered.
- **EVD-008** is not a file. The server computed the hash of the upload in memory and did not store it.

The strongest timing record is for the capture. Its hash appears in commit `fbca969`, dated 2026-12-03T18:14:38Z, 10 min 54 s after the last packet. The commit is unsigned, so this date is supporting evidence, not an independent timestamp.

## 2. Evidence inventory

| ID | Evidence | Class | SHA-256 | Status on 2026-12-23 |
|---|---|---|---|---|
| [EVD-001](acquisition-records/EVD-001.md) | lab24-incident.pcap | Original capture | `d789b888…03cb` | Verified copy available |
| [EVD-002](acquisition-records/EVD-002.md) | lab24-fast.log | Alert log | `78934110…d946` | Verified copy available |
| [EVD-003](acquisition-records/EVD-003.md) | eve.json | Original log | GAP | Not verified |
| [EVD-004](acquisition-records/EVD-004.md) | lab24-eve-no-stats.json | Derived evidence | `83e36bd4…c82c` | Verified copy available |
| [EVD-005](acquisition-records/EVD-005.md) | update.ps1 (rebuilt) | Extracted file | `e710f307…b695` | Reproducible from EVD-001 |
| [EVD-006](acquisition-records/EVD-006.md) | sync (rebuilt CSV) | Extracted file | `24164f92…647d` | Reproducible from EVD-001 |
| [EVD-007](acquisition-records/EVD-007.md) | clientes-export.csv | Corroborating evidence | `24164f92…647d` | Not verified |
| [EVD-008](acquisition-records/EVD-008.md) | Server receipt record (no file) | Corroborating evidence | `24164f92…647d` | No file by design |
| [EVD-009](acquisition-records/EVD-009.md) | lab22.rules | Technical artefact | `81ea549e…e257` | Verified copy available |
| [EVD-010](acquisition-records/EVD-010.md) | 01-attacker-server-download-beacons-upload.png | Contemporaneous record | `74e763a9…7e15` | Verified copy available |
| [EVD-011](acquisition-records/EVD-011.md) | 02-victim-scan-and-upload-hash.png | Contemporaneous record | `a3f4edc6…f4ad` | Verified copy available |
| [EVD-012](acquisition-records/EVD-012.md) | c2.py | Technical artefact | `1f232292…138f` | Verified copy available |

Full hashes and fields: [`evidence-inventory.csv`](evidence-inventory.csv). EVD-010 to EVD-012 were added to the nine items first proposed, because they are the only surviving source for EVD-008 and part of the support for EVD-005 and EVD-007.

## 3. Original and derived evidence

![Relationship between original and derived evidence](evidence-relationships.svg)

Solid arrows show processing or recording. Dashed lines show corroboration. Orange boxes are items with no verified file.

EVD-006, EVD-007 and EVD-008 share one hash, which corroborates that the content was the same at the source, on the wire and at the destination. They keep separate identifiers because each was acquired in a different way.

## 4. Acquisition and transfer history

| ID | Evidence | Date and time (UTC) | From → to | Basis |
|---|---|---|---|---|
| Acquisition | EVD-001 | First packet 2026-12-03T17:45:17.755Z, last 18:03:44.237Z | Kali `eth1` → `~/lab24/` | Contemporaneous |
| Acquisition | EVD-002, EVD-003 | 2026-12-03, during the capture; start and end: GAP | Suricata → `~/lab24/suricata/` | Contemporaneous |
| Record | EVD-007 | 2026-12-03T18:03:42Z to 18:03:44Z (victim clock) | Hash read on the Windows VM | Contemporaneous |
| Record | EVD-008 | 2026-12-03T18:03:44Z | Hash printed by the server | Contemporaneous |
| MOV-001 | EVD-001 | 2026-12-03, between 18:03:44Z and 18:29:57Z; exact time: GAP | Kali VM → Analysis machine | Contemporaneous |
| MOV-002 | EVD-002, EVD-004 | 2026-12-03, before 18:29:57Z; exact time: GAP | Kali VM → Analysis machine | Retrospective |
| MOV-003 | EVD-009 | 2026-12-01T20:30:57Z | GAP: source machine not recorded → Repository, commit ce54234 | Retrospective |
| MOV-004 | EVD-010, EVD-011, EVD-012 | 2026-12-03T18:14:38Z | GAP: source machine not recorded → Repository, commit fbca969 | Retrospective |
| MOV-005 | EVD-001, EVD-002, EVD-004 | 2026-12-03T18:29:57Z | GAP: source machine not recorded → Repository, commit d086087 | Retrospective |
| MOV-006 | EVD-001, EVD-002, EVD-004 | 2026-12-23T19:02:37Z | Repository, commit 70d9ad7 → Temporary Linux container | Contemporaneous with the check |

Full records, with hashes before and after: [`custody-register.csv`](../../../methodology/chain-of-custody/custody-register.csv).

## 5. Processing of derived files

| Record | From → to | Procedure | Can it be repeated? |
|---|---|---|---|
| [PRC-001](processing-records/PRC-001.md) | EVD-003 → EVD-004 | Removal of 156 `stats` events; command: GAP | No: original and command missing |
| [PRC-002](processing-records/PRC-002.md) | EVD-001 → EVD-005 | `tshark --export-objects http` | Yes, repeated in PRC-004 |
| [PRC-003](processing-records/PRC-003.md) | EVD-001 → EVD-006 | `tshark --export-objects http` | Yes, repeated in PRC-004 |
| [PRC-004](processing-records/PRC-004.md) | EVD-001 → EVD-005, EVD-006 | Integrity check and new extraction on 2026-12-23 | Yes |

## 6. Findings linked to evidence

| Finding in the report | Evidence |
|---|---|
| F1 Script downloaded | EVD-001, EVD-002, EVD-004, EVD-005 |
| F2 Periodic check-ins | EVD-001, EVD-002, EVD-004 |
| F3 Hostname disclosed | EVD-001, EVD-004 |
| F4 Discovery and port scan | EVD-001, EVD-002, EVD-004 |
| F5 Customer data uploaded | EVD-001, EVD-002, EVD-004, EVD-006, EVD-007, EVD-008 |
| F6 No DNS on the wire | EVD-001 |

## 7. Integrity manifest

From the repository root:

```console
sha256sum -c module06-dfir-investigation/lab26-timeline-iocs-and-report/chain-of-custody/integrity-manifest/SHA256SUMS
```

The [manifest](integrity-manifest/SHA256SUMS) covers the seven published files. The hashes of EVD-009 to EVD-012 were first computed on 2026-12-23, so they protect those files from now on and say nothing about earlier changes beyond what the Git history shows.

## 8. Gaps

| # | Gap | Effect | Can it still be closed? |
|---|---|---|---|
| 1 | Hash of the original `eve.json` (EVD-003) | EVD-004 cannot be tied to its source | Partly: if the file is still on the Kali VM, hash it and repeat the filter |
| 2 | Command, tool and time of the `eve.json` filter | PRC-001 is not reproducible | Partly: shell history on Kali, if kept |
| 3 | Exact start and end of the capture | Only the first and last packets are known | No |
| 4 | Versions of `tcpdump` and of the `tshark` used on 2026-12-03 | Tool conditions are incomplete | Partly: package logs on Kali |
| 5 | Method and time of the copy from Kali, and hash of the logs before it | Integrity before publication is not shown for EVD-002 and EVD-004 | Partly: compare with the originals, if they exist |
| 6 | Hash of the live rules file, `minhas.rules` | Equality with EVD-009 is supported, not demonstrated | Partly: hash the file on Kali |
| 7 | Whether the originals on both VMs still exist | Preservation of originals is not confirmed | Yes: check the VMs |

## 9. Validation checklist

| Item | Status |
|---|---|
| Unique identifiers | Met |
| Sources documented | Met |
| Collector identified | Met |
| Dates and times recorded | Partial: gaps 2, 3 and 5 |
| Tools and versions documented | Partial: gap 4 |
| Acquisition parameters recorded | Met for the capture and Suricata |
| Hashes computed after acquisition ended | Met for EVD-001; time not recorded for the others |
| Originals preserved | **Not verified**: gap 7 |
| Working copies verified | Met for EVD-001; partial for the logs: gap 5 |
| Transfers recorded | Partial: gap 5 |
| Derived files with their own identifiers | Met |
| Transformations documented | Partial: gap 2 |
| Manifests protected | Partial: versioned in Git, but not signed and with no confirmed external copy |
| Collection limitations recorded | Met |
| Findings linked to evidence | Met: section 6 |
| Published material reviewed for confidentiality | Partial: content is synthetic and lab-only, but no formal review was recorded |
| Archiving and retention defined | Defined in POP-DFIR-001, section 5.7; not yet carried out |
