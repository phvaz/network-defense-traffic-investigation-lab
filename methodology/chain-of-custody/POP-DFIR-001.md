# POP-DFIR-001: Digital Evidence Chain of Custody Procedure

| | |
|---|---|
| **Project** | Network Defense & Traffic Investigation Lab |
| **Code** | POP-DFIR-001 (POP: *Procedimento Operacional Padrão*, standard operating procedure) |
| **Version** | 1.0, 2026-12-23 |
| **Responsible** | Paulo Vaz |
| **Guidance** | Mentoria de Investigação Cibernética |
| **Applies to** | All 26 labs of this project, as a method. First applied to [Module 06](../../module06-dfir-investigation/lab26-timeline-iocs-and-report/chain-of-custody/) |

## 1. Objective

Define how digital evidence is identified, collected, acquired, preserved, stored, moved, processed and archived, so that each item has integrity, traceability, confidentiality, access control and named handlers, and each result can be reproduced. Authenticity is supported by documentation and corroboration, not by a hash alone.

## 2. Standards

| Reference | Used for |
|---|---|
| ISO/IEC 27037 | Identification, collection, acquisition and preservation, including evidence from networks |
| ISO/IEC 27041 | Suitability of investigative methods |
| ISO/IEC 27042 | Analysis and interpretation |
| ISO/IEC 27043 | Incident investigation processes |
| RFC 3227 | Collection, order of volatility and archiving |
| NIST SP 800-86 | Forensic techniques in incident response |

This procedure is informed by these references. It does not claim certified compliance with them.

## 3. Hash and chain of custody

| Cryptographic hash | Chain of custody |
|---|---|
| Checks the integrity of content | Documents the path of the evidence |
| Compares files | Identifies who handled them |
| Detects differences | Records access and transfers |
| Does not show origin by itself | Documents origin and context |
| Technical control | Technical and documentary process |

A valid hash can coexist with a poorly documented chain. A hash taken after a file was changed does not show that the file matches the original capture.

For every item, the records must answer: what it is, where it was found, who collected it, when, how and with which tools, where it is stored, who had access, what was done to it, whether derived files were produced, and whether integrity was kept.

## 4. Workflow

| Step | Action | Record |
|---|---|---|
| 1. Identification | List the possible sources; assign an identifier | `evidence-inventory.csv` |
| 2. Collection and acquisition | Collect in order of volatility; document the context | [`evidence-record.md`](templates/evidence-record.md) |
| 3. Integrity check | Compute SHA-256 once the file is closed | `integrity-register.csv` |
| 4. Preservation | Protect the original; keep a second copy | `evidence-inventory.csv` |
| 5. Transfer | Record each transfer, with a hash before and after | [`custody-transfer.md`](templates/custody-transfer.md), `custody-register.csv` |
| 6. Examination and processing | Work on verified copies; register derived files | [`processing-record.md`](templates/processing-record.md), `processing-register.csv` |
| 7. Documentation | Link each finding to its evidence | Final report |
| 8. Archiving or disposal | Close the case; apply the retention rule | `custody-register.csv` |

## 5. Operating rules

### 5.1 Identification

Sources in this project: PCAP and PCAPNG captures, Suricata and JSON logs, firewall records, ARP tables, network and environment configuration, rebuilt files, detection rules, tool output, screenshots and time records.

Identifier format: `NDTIL-M06-EVD-001` = project, module, evidence, sequential number. Two files with the same hash but different origins receive **different** identifiers.

### 5.2 Collection and acquisition

Record at the time of collection:

- start and end time in UTC, time zone and clock reference
- machine, operating system and network interface
- tool and **version**, full command, parameters and capture filter
- person responsible and storage location
- errors, interruptions and limitations
- for network captures: sensor position, coverage and packet-loss statistics

### 5.3 Integrity

Compute the hash after the tool has finished writing and the file is closed:

```console
sha256sum lab24-incident.pcap > SHA256SUMS
sha256sum -c SHA256SUMS
```

Protect the manifest: whoever can replace both the file and its hash defeats the check. Keep a copy of the manifest outside the evidence location and, where possible, sign it.

### 5.4 Preservation

- Keep originals separate from working material, with restricted access and, where applicable, encryption.
- Keep at least one redundant copy.
- Analyse verified copies, not originals.
- Log access and repeat the integrity check periodically.

GitHub is a place to **publish** authorised or sanitised material. It is not the only place where originals are kept.

### 5.5 Processing

Any extraction, filter or conversion creates a new item with its own identifier and hash. Different hashes between an original and its derived file do not break the chain, as long as the original is preserved, its hash is recorded, and the transformation is documented and repeatable.

### 5.6 Retrospective records

| Mark | Meaning |
|---|---|
| **[C]** | Recorded at the time of the investigation |
| **[R]** | Reconstructed or checked later, from existing records |
| **GAP** | Not recorded. Left open, never filled with an assumed value |

### 5.7 Archiving and retention

Originals are kept for as long as the project is published. Disposal is recorded in the custody register with date, reason and method.

## 6. Forms and registers

| Code | Form |
|---|---|
| FRM-DFIR-001 | [Individual evidence record](templates/evidence-record.md) |
| FRM-DFIR-002 | [Transfer record](templates/custody-transfer.md) |
| FRM-DFIR-003 | [Processing record](templates/processing-record.md) |

Registers: [inventory](evidence-inventory.csv) · [custody](custody-register.csv) · [processing](processing-register.csv) · [integrity](integrity-register.csv). They currently hold Module 06 only.
