# Scientific integrity, backup and recovery

Established: 2026-12-06.
Status: Recovery requirements documented.
Independent backup implementation pending.

## 1. Verified scientific integrity

Runtime verification at 2026-12-06T16:14:20Z
established:

- Canonical schema version: 1.
- Scientific observations: 5045.
- Native source records: 5045.
- Observation provenance links: 5070.
- Registered raw payloads: 4.
- Fetch runs: 9.
- Catalogue releases: 1.
- SQLite quick_check: PASS.
- Foreign-key violations: zero.

These results establish database-level integrity
for the tested canonical archive.

They do not constitute a fresh comprehensive
raw-file checksum audit.

The canonical CHIME Catalog 2 archive remains intact.

Experimental Outrigger ingestion and schema-2
validation remain distinct from production ingestion.

## 2. Original evidence preservation

Preserve:

- Original provider response bytes.
- Native scientific identifiers.
- Catalogue releases and revisions.
- Observation epochs and native time scales.
- Measurement values, units and uncertainties.
- Acquisition parameters and timestamps.
- Provenance associations.
- Provider-specific quality flags.
- Conflicting and superseded scientific records.
- Scientific normalization versions.
- Reproducible derived analysis products.

Normalization must not silently erase scientific
meaning or overwrite original provider evidence.

Preserve redistribution restrictions and document
provider access conditions.

## 3. Acquisition integrity

Future provider adapters must demonstrate:

- Response validation.
- Schema compatibility.
- Transactional ingestion.
- Idempotent replay.
- Interrupted-acquisition recovery.
- Explicit failure reporting.
- Preservation of acquisition provenance.
- Version-aware scientific identity.
- Bounded acquisition resource usage.

Do not enable unattended acquisition until the
appropriate acceptance gates have passed.

## 4. Existing recovery snapshots

Same-machine recovery snapshots identified:

~/radio-backups/snapshots/20261203T195315464576Z

~/radio-backups/snapshots/20261205T234303Z

Both contain compressed project archives and
SHA-256 manifests.

Earlier restoration and SQLite validation tests
were documented as successful.

Fresh restoration has not been performed during
this reconciliation.

Both snapshots remain vulnerable to failure or
loss of the Pavilion's storage.

## 5. Proposed independent backup architecture

Maintain local Pavilion recovery snapshots.

Establish an independently stored, encrypted,
versioned backup of critical Pavilion scientific
assets through the broader SableLinux backup project.

The proposed Z890 backup architecture includes:

- Dedicated internal NVMe backup storage.
- Separate machine and project backup namespaces.
- Scheduled versioned backups.
- External 5 TB offline backup storage.
- Weekly external backup replication and verification.

Pavilion acquisition must not depend on Z890
availability or successful remote backup execution.

Backup transfer failures must remain distinguishable
from acquisition failures.

Storage configuration, transport, authentication
and scheduling require separate validation.

## 6. Backup scope

Preserve:

- Complete Git history and local branches.
- Uncommitted and unpublished development.
- Scientific SQLite databases.
- Original provider payloads.
- Acquisition logs and state.
- Provider configuration.
- Candidate and crossmatch evidence.
- Scientific reports and exports.
- Engineering documentation and journals.
- Service definitions and scheduled operations.
- Dependency and environment specifications.

Credentials and sensitive configuration require
encrypted, access-controlled storage.

Do not publish private credentials through GitHub.

Use transaction-consistent SQLite backup procedures
when backing up active databases.

## 7. Pre-migration acceptance requirements

Before any canonical schema migration:

1. Verify the current canonical database.
2. Review migration code and schema compatibility.
3. Validate the migration on an isolated copy.
4. Create a fresh recoverable backup.
5. Verify backup fingerprints.
6. Demonstrate restoration.
7. Record scientific population counts.
8. Obtain authorization for production migration.
9. Validate production ingestion and replay.
10. Verify scientific and provenance continuity.

Do not treat successful experimental migration
as authorization for production modification.

## 8. Operational recovery requirements

Recurring acquisition must eventually demonstrate:

- Correct scheduler behavior.
- Appropriate locking and concurrency control.
- Recovery after network interruption.
- Recovery after process interruption.
- Persistence across SSH logout and reboot.
- Idempotent resumed acquisition.
- Correct provider request-rate enforcement.
- Explicit acquisition health reporting.

User lingering was disabled at the December 6
runtime checkpoint.

If user-level services are selected, validate
their persistence requirements before deployment.

No scheduling changes are authorized by this document.

## 9. Z890 operating environment transition

The project owner intends to migrate the Z890
research environment from Kubuntu to SableLinux.

Radio Astronomy's authoritative acquisition
environment remains the Pavilion, sable-hp.

The Z890 transition does not authorize relocating
Pavilion acquisition or changing its canonical archive.

Future Z890 scientific analysis must use validated,
independently transferable scientific evidence.

The existing Euclid installation on pots requires
preservation through the Z890 transition.

Transfer of Euclid acquisition responsibility remains
a separately authorized engineering undertaking.

## 10. Current limitations

- Independent physical backup remains unverified.
- Fresh comprehensive raw-file audit remains pending.
- Canonical schema-2 migration remains pending.
- Production Outrigger integration remains pending.
- Recurring acquisition remains unvalidated.
- Multi-provider production acquisition remains pending.
- Independent Z890 analysis exports remain unvalidated.
- Cross-project evidence interfaces remain specifications.

No scientific database, storage device, acquisition
service or scheduled operation was modified during
this reconciliation.

## References

- [Scientific objectives](OBJECTIVES.md)
- [Architecture](ARCHITECTURE.md)
- [Engineering state](ENGINEERING_STATE.md)
- [Cross-project evidence](CROSS-PROJECT-EVIDENCE.md)
- [Development journal](DEVELOPMENT_JOURNAL.md)

## December 12 integrity reconciliation

- CHIME inventory payload checksums: 2/2 verified.
- Canonical SQLite quick_check: OK.
- APF content-addressed file validation: 8/8.
- GBT content-addressed file validation: 10/10.
- GBT representative array decoding: 10/10.

These checks do not establish complete calibration,
full-array readability or independent backup recovery.

The expanded Breakthrough Listen archive requires
fresh backup and restoration acceptance.

See [December 12 checkpoint](checkpoints/2026-12-12.md).
