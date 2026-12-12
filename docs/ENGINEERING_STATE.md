# Engineering reconciliation checkpoint

Verified: 2026-12-06T16:14:20Z.
Host: sable-hp.
Branch: main.

## Authoritative deployment

- Hardware: HP Pavilion.
- Operating system: SableLinux.
- Kernel: 6.16.1-sable-beta1-test1.
- Project root: ~/radio-live.
- Python: 3.13.7.
- SQLite: 3.47.0.
- Canonical database: database/radio.sqlite3.
- Recovery snapshots: ~/radio-backups/snapshots.

The Pavilion remains the authoritative acquisition,
indexing and monitoring environment.

The Z890 remains the intended higher-computation
scientific analysis environment.

## Repository verification

Authenticated GitHub read access verified.

Pre-reconciliation local and remote HEAD:

ebfc066d516e2a9701cacad62b5e1f353e104a43

All committed history synchronized.

Three unpublished provider prototypes remain
outside the reconciliation documentation commit:

- scripts/gaia_query.py
- scripts/mast_query.py
- scripts/vo_coverage.py

Their SHA-256 fingerprints were recorded and verified
before documentation modifications.

## Canonical scientific archive

| Table | Population |
|---|---:|
| catalog_releases | 1 |
| checkpoints | 1 |
| fetch_payloads | 9 |
| fetch_runs | 9 |
| observation_links | 5070 |
| observations | 5045 |
| raw_payloads | 4 |
| source_records | 5045 |
| sources | 1 |

Database schema: version 1.
Database size: 13869056 bytes.
SQLite quick_check: PASS.
Foreign-key violations: zero.

The canonical CHIME Catalog 2 population remains
unchanged from the previous documented checkpoint.

Schema version 2 remains experimental.
Canonical Outrigger integration remains pending.

## Operational verification

- User systemd bus: available.
- User lingering: disabled.
- Active acquisition processes: none detected.
- Matching radio system services: none detected.
- Matching radio user services: none detected.
- Matching recurring acquisition timers: none detected.
- Matching installed user unit files: none detected.

The inspected scheduler state directory contained
a zero-byte acquisition.lock file.

The existence of a lock file alone does not establish
an active acquisition process.

Continuous acquisition is not operational at this
checkpoint.

The previously reported one-day monitor restart
arrangement was not detected as an active service
during this inspection.

## Storage and recovery

- Project footprint: approximately 26 MiB.
- Raw acquisition directory: approximately 12 MiB.
- Filesystem capacity: approximately 288 GiB.
- Available filesystem space: approximately 250 GiB.

Existing same-machine recovery snapshots:

- 20261203T195315464576Z
- 20261205T234303Z

Both snapshots contain compressed project archives
and SHA-256 manifests.

Earlier restoration tests were documented as successful.
A fresh restoration and independent physical backup
have not been demonstrated during this reconciliation.

## Coordinated scientific mission

Radio Astronomy assumes primary responsibility for
broader external observatory API integration,
public scientific archive acquisition, radio and
optical SETI research and multi-observatory evidence
acquisition.

Rubin/Fink acquisition remains independent.

CISI provides specialized defensive scientific
infrastructure intelligence through ASTROSEC.

See OBJECTIVES.md and ARCHITECTURE.md.

## Engineering continuation

Resume RAD-P23 from the latest verified unfinished
acceptance gate.

Preserve the existing canonical archive.

Priorities:

1. Inventory and review acquisition scripts.
2. Review unpublished provider prototypes.
3. Validate temporary schema-2 compatibility.
4. Establish a fresh recoverable pre-migration snapshot.
5. Complete authorized canonical Outrigger integration.
6. Complete remaining CHIME catalogue integrations.
7. Validate reusable provider adapter architecture.
8. Validate one non-CHIME provider end-to-end.
9. Validate recurring acquisition and recovery.
10. Validate independent scientific exports to Z890.

No production database migration or acquisition
activation occurred during mission reconciliation.

---

The following earlier engineering checkpoint is
preserved as historical context. Later verified
runtime evidence supersedes earlier statements.

---

# Engineering State

Checkpoint: 2026-12-06 UTC
Host: sable-hp
Branch: main

Status vocabulary: PASS, PARTIAL, FAIL, BLOCKED,
NOT TESTED.

| Gate | Current evidence | Status |
|---|---|---|
| Pavilion runtime | Existing operational host and project | PASS |
| Git integration | GitHub main synchronization previously verified | PASS |
| CHIME connectivity | Successful inventory requests | PASS |
| CHIME Catalog 2 archive | 5,045 / 5,045 | PASS |
| CHIME other catalogs | Remote inventories known; production ingestion incomplete | PARTIAL |
| Outrigger ingestion | Experimental ingestion/replay evidence | PARTIAL |
| Raw payload integrity | Historical checksum audit passed | PASS |
| Backup recovery | Snapshot and restored-file/SQLite validation passed | PASS |
| ALMA connectivity | Anonymous TAP queries successful | PASS |
| CASDA connectivity | Anonymous TAP/schema queries successful | PASS |
| Gaia connectivity | ARI TAP queries successful | PASS |
| MAST connectivity | Archival queries successful | PASS |
| NRAO connectivity | Schema successful; metadata query timeout | PARTIAL |
| CDAWeb connectivity | Dataset and variable discovery successful | PASS |
| VizieR connectivity | Timeouts | BLOCKED |
| Generic provider framework | Not established | NOT TESTED |
| Multi-provider ingestion | Not established | NOT TESTED |
| Recurring acquisition | No validated timers | FAIL |
| CHIME monitor service | Daily auto-restart arrangement unsuitable | FAIL |
| Consistent Z890 exports | Requires further validation | NOT TESTED |
| Z890 analysis integration | Deferred | NOT TESTED |

## Current canonical CHIME state

Database schema version: 1.
Observations: 5,045.
Source records: 5,045.
Raw payloads: 4.
Fetch runs: 9.
Observation links: 5,070.
Catalog releases: 1.

Integrity check: previously reported OK.

## Operational cautions

Automatic acquisition is disabled.
Remote polling is disabled.
No recurring timers were present in the December 5 audit.
The monitor service reported auto-restart with a one-day delay.

Do not infer continuous acquisition from successful manual queries.

## Immediate acceptance gates

1. Audit every existing script and provider prototype.
2. Verify canonical schema and migration history.
3. Repair and manually validate CHIME monitoring.
4. Complete all five CHIME catalog integrations.
5. Establish generic provider adapter contract.
6. Implement and validate one non-CHIME ingestion adapter.
7. Validate recovery, snapshots and scheduling.
8. Update this document against actual runtime output.

## 2026-12-12 — Superseding operational checkpoint

| Gate | Status |
|---|---|
| Pavilion runtime | PASS |
| Journal access | PASS |
| GitHub synchronization | PASS |
| CHIME Catalog 2 preservation | PASS |
| SQLite quick_check | PASS |
| Scheduled CHIME inventory monitoring | PASS |
| Longitudinal monitoring assessment | PASS |
| Metadata degradation handling | PARTIAL |
| Automatic catalogue ingestion | DISABLED |
| Remaining CHIME integration | PARTIAL |
| APF product structural validation | PASS |
| GBT product sample decoding | PASS |
| Full scientific array validation | PENDING |
| Provider manifest reconciliation | PENDING |
| Generic provider adapter | PENDING |
| Independent expanded-archive backup | UNVERIFIED |
| Z890 readiness | PASS |
| Z890 scientific environment | PENDING |
| Consistent scientific exports | PENDING |

Monitoring is operational but metadata completeness
validation requires improvement before automatic ingestion.

RAD-P23 remains unfinished.

Detailed evidence:
[December 12 checkpoint](checkpoints/2026-12-12.md).
