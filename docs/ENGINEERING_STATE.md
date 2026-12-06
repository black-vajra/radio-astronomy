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
