# RadioAstronomyDataAnalysis
## Engineering state — 2026-12-02

### Verified Pavilion baseline

- Host: sable-hp
- Account: sable
- OS: Sable Linux 1.0
- Kernel: 6.16.1-sable-beta1-test1
- CPU: Intel Core i3-8100, 4 cores
- RAM: 15 GiB usable, 12 GiB available at audit
- Python: 3.13.7
- SQLite: 3.47.0
- OpenSSL: 3.5.2
- Filesystem: ext4, /dev/sda3
- Available storage at audit: approximately 250 GiB
- Project root: /home/sable/radio-live

### Acceptance gates

| Component | Status |
|---|---|
| Pavilion identity | PASS |
| Python standard library | PASS |
| SQLite in-memory operations | PASS |
| Clock synchronization | PASS |
| DNS resolution | PASS |
| Default HTTPS verification | PASS |
| Explicit CA bundle verification | PASS |
| Directory architecture | PASS |
| Filesystem write/read/fsync | PASS |
| SHA-256 verification | PASS |
| Local project configuration | PASS |
| Official source contracts | PARTIAL |
| Source connectivity | PASS — CHIME/FRB |
| Persistent SQLite archive | PASS |
| Idempotent ingestion | PASS |
| Failure recovery | PASS — controlled simulations |
| Storage limit enforcement | NOT TESTED |
| Continuous monitoring | NOT IMPLEMENTED |
| Z890 analysis | DEFERRED |
| Rubin cross-correlation | DEFERRED |

### Engineering decisions

- Use Python standard library initially.
- Use default secure SSL context.
- Preserve original provider payloads.
- Separate observation, publication and retrieval times.
- No automatic deletion of scientific records.
- No automatic services until manual validation.
- Keep Rubin infrastructure independent.
- Initial logical storage ceiling: 20 GiB.
- Storage limits are configured but not yet enforced.


### Validated acquisition progress

- Persistent pagination: PASS.
- Automatic page resumption: PASS.
- Transactional checkpoint rollback: PASS.
- Independent payload and observation checksums: PASS.
- Canonical observations: 5045.
- Catalog coverage: 5045 of 5045 rows (100%).
- Full catalog acquisition: PASS.
- Actual power-loss recovery: NOT TESTED.
- Complete catalog uniqueness: PASS.


### Current validated milestones

| Component | Status |
|---|---|
| Complete historical catalog acquisition | PASS |
| JSON normalization | PASS |
| Complete identity coverage | PASS |
| Full catalog replay | PASS |
| Byte-for-byte database replay integrity | PASS |
| Scientific descriptive baseline | PASS |
| Extreme-value review | PASS |
| Operational health reporting | PASS |
| Local Git initialization | PASS |
| Scientific data exclusion from Git | PASS |
| Initial Git commit | PENDING |
| GitHub remote | PENDING |
| Remote catalog monitoring | NOT IMPLEMENTED |
| Continuous acquisition | DISABLED |
| Independent backups | NOT IMPLEMENTED |

### Archive baseline

- CHIME/FRB Catalog 2, version 20251231.
- 5045 scientific measurement rows.
- 4539 distinct detected events.
- 83 repeating sources.
- 4 original raw payloads.
- 7 successful fetch runs.
- 5065 verified provenance links.
- API checkpoint remains at page 3.
- Bulk catalog coverage is independently complete.

### Remaining limitations

- Provider redistribution license unresolved.
- Explicit API rate limits unresolved.
- Actual power-loss recovery untested.
- Storage limits are preliminary safeguards.
- Automated scheduling not implemented.
- Scientific backup and export not implemented.
- Scientific review targets remain unconfirmed.

## 2026-12-03 — Latest engineering state

This section supersedes earlier operational status entries.

| Component | Status |
|---|---|
| Canonical schema version 1 | PASS |
| Catalog 2 archive integrity | PASS |
| Local backup restoration | PASS |
| Independent off-machine backup | NOT IMPLEMENTED |
| Remote catalog inventory | PASS |
| Live catalog comparison | PASS |
| Simulated revision detection | PASS |
| Continuous local terminal display | PASS |
| Persistent scheduler planning | PASS |
| Automatic remote polling | DISABLED |
| Outrigger complete raw acquisition | PASS |
| Temporary schema-2 migration | PASS |
| Temporary Outrigger ingestion | PASS |
| Temporary Outrigger replay | PASS |
| Compatibility regression verification | PARTIAL |
| Canonical schema-2 migration | NOT PERFORMED |
| Canonical Outrigger ingestion | NOT PERFORMED |
| Rubin cross-correlation | PLANNED |
| GitHub integration | DEFERRED |

### Canonical scientific archive

- Schema version: 1.
- Catalog 2 observations: 5045.
- Catalog 2 distinct event IDs: 4539.
- Repeating sources: 83.
- Registered scientific raw payloads: 4.
- Registered fetch runs: 7.
- Observation provenance links: 5065.

Outrigger and inventory payloads are separately
preserved and await full canonical integration.

Database SHA-256:
d68a40c0912c9cc0b3652ebf9888e66f147d08b133a5bcef216df054df7fbf7a

### Operational constraints

Pavilion availability is intermittent.
No assumption of overnight acquisition is permitted.
Monitoring gaps must be distinguished from absence
of astronomical activity.

Provider polling limits and redistribution licensing
remain unresolved.

### Next engineering operation

Complete RAD-P13-008 regression verification before
any canonical database migration.


### Final session status — 2026-12-03 15:21 EST

- RAD-P13-008 schema-1 compatibility: PASS (observed results).
- Schema-2 operational compatibility: NOT TESTED.
- Canonical schema remains version 1.
- Canonical database unchanged.
- Automatic acquisition disabled.
- Next step: temporary schema-2 operational validation.

This entry supersedes the earlier PARTIAL compatibility status.

## 2026-12-04 — GitHub integration

- Canonical repository: https://github.com/black-vajra/radio-astronomy
- Authoritative acquisition host: sable-hp
- Authoritative acquisition workspace: /home/sable/radio-live
- Primary branch: main
- Initial commit: cdb20ce
- Dedicated repository SSH authentication: PASS
- Preliminary credential audit: PASS
- Scientific data exclusion: PASS
- Initial Git commit: PASS
- GitHub write access: PASS
- Initial remote push: PASS
- Scientific database migration: NOT PERFORMED
- Automatic acquisition: DISABLED

The radio astronomy repository remains independent
of Rubin/Fink. Multiwavelength interoperability will
be developed through documented interfaces.
