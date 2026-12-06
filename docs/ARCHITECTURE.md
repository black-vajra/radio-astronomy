# Radio Astronomy Acquisition Architecture

Status: consolidation proposed; not yet fully implemented.

## Hardware

Pavilion sable-hp is authoritative for acquisition and preservation.
Z890 is an independent downstream analysis workstation.

No shared live SQLite database over a network filesystem.

## Target acquisition pipeline

Provider adapter
 -> bounded request
 -> immutable raw payload
 -> SHA-256 verification
 -> schema validation
 -> transactional normalization
 -> checkpoint
 -> operational report
 -> consistent database snapshot
 -> downstream analysis

## Storage

Preserve:
- Original provider payloads.
- Native identifiers and revisions.
- Observation timestamps and time scales.
- Retrieval and publication timestamps separately.
- Original measurement units.
- Coordinate frames, epochs and uncertainties.
- Provider metadata, request parameters and response checksums.

No automatic deletion of valid scientific records.

## Database direction

Prefer one authoritative acquisition database unless
schema inspection demonstrates a compelling reason to separate
provider-specific storage.

Preserve source-scoped identifiers. Record acquisition runs,
raw payloads, source records, observations, catalog releases,
relationships and checkpoints.

Schema migrations must be versioned and tested against backups.

## Provider adapter contract

Each adapter should provide:
- Provider and collection identity.
- Documented endpoint and access requirements.
- Bounded request and timeout configuration.
- Pagination or file-discovery behavior.
- Stable native record identity.
- Revision handling.
- Raw payload preservation.
- Normalization and validation.
- Idempotent replay.
- Acquisition provenance and reporting.

Support TAP, REST, paginated catalogs and file-based archives
without assuming identical provider semantics.

## Operational requirements

- Bounded retries and provider-aware throttling.
- TLS verification.
- Locking and overlap protection.
- Atomic writes.
- Transactional database updates.
- Checkpoint only after successful commit.
- Recovery after interruption.
- Disk-space monitoring.
- Verified backup and restoration.
- No automatic startup until manual operation passes.

## Acquisition versus analysis

The Pavilion acquires and preserves.
The Z890 consumes consistent, checksummed snapshots.

Scientific analysis products remain separately versioned.
Neither a new catalog release nor a successful metadata query
automatically constitutes a new astronomical observation.
