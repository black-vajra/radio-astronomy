# Coordinated architecture reconciliation

Established: 2026-12-06.

## Coordinated research projects

Radio Astronomy / Optical SETI Research:
https://github.com/black-vajra/radio-astronomy

Rubin Observatory Data Analysis:
https://github.com/black-vajra/rubin-fink-astronomy

Critical Infrastructure Security Intelligence:
https://github.com/black-vajra/critical-infrastructure-security-intelligence

Maintain independent repositories, databases,
configuration, scientific acquisition and services.

Provide relevant independently validated observational
evidence to Rubin for candidate investigations,
cross-catalogue correlation and scientific analysis.

Consume relevant independently validated CISI
intelligence concerning scientific infrastructure,
archive availability, security and evidence integrity.

Do not establish mandatory cross-project operational
dependencies.

The existing Euclid installation on Kubuntu pots remains
operational until a separately authorized and validated
transfer of acquisition responsibility.


## Hardware and operational boundaries

The Pavilion, sable-hp, remains the independent
authoritative acquisition environment.

The Z890 is the intended higher-computation
scientific analysis environment.

General-purpose external astronomical acquisition
belongs to Radio Astronomy.

Rubin retains responsibility for Rubin/Fink
observations and its own scientific classifications.

CISI retains responsibility for specialized
defensive scientific infrastructure intelligence.

Preserve immutable original evidence and validated,
version-aware supplemental evidence.

Do not create a shared mandatory operational database
between the three projects.

The existing architecture and engineering design
are preserved below.

---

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

## Cross-project evidence specification

See [Cross-project scientific evidence interfaces](CROSS-PROJECT-EVIDENCE.md).

The proposed interface is compatible with Rubin's
specification version 0.1.

Radio Astronomy produces independently validated
scientific evidence and consumes relevant defensive
CISI/ASTROSEC intelligence.

Longitudinal acquisition and targeted scientific
acquisition remain distinct operational modes.

No automated cross-project dependency is established.

## Scientific integrity and recovery

See [Scientific integrity and recovery](INTEGRITY-AND-RECOVERY.md).

Preserve independently recoverable scientific evidence.
Existing local snapshots are not independent physical
backups.

The proposed broader Z890 backup infrastructure must
not introduce a mandatory acquisition dependency.

## December 12 Z890 readiness

The SableLinux Z890 research volume is mounted and
writable. Independent SSH access to the Pavilion and
GitHub authentication are verified.

A separate computational environment and consistent
scientific export pathway remain to be implemented.

The Pavilion retains independent acquisition authority.

See [Z890 analysis](Z890-ANALYSIS.md).
