# Development journal

## 2026-12-01 — Project initiation

Established project architecture, scientific objectives,
hardware responsibilities and engineering acceptance gates.

## 2026-12-02 18:57:45 UTC — RAD-P01-001

Initial Pavilion readiness audit executed.

Hardware, Python, SQLite, DNS, clock and storage passed.
CA trust initially PARTIAL pending HTTPS validation.

## 2026-12-02 19:02:39 UTC — RAD-P01-002

PASS: Default and explicit CA trust verification.

Both connections negotiated TLS 1.3 and returned HTTP 200.
Default certificate directory supports on-demand loading.
No operating system changes required.

Phase 1 completed.

## 2026-12-02 19:05:00 UTC — RAD-P02-001

PASS: Directory infrastructure established.

Created project root and 13 subdirectories.
Ownership: sable:sable.
Directory permissions: 0700.
Filesystem: ext4 on /dev/sda3.

Persistent write, fsync, read and SHA-256 tests passed.

Test payload SHA-256:
a7932a317e55d5dda4a858f3edc033252826a6fef23e23f2ffb27bd2e720b2ba

Temporary test file removed.
Initial directory consumption: 56 KiB.

No astronomical data acquired.
No database initialized.
No services modified.

## 2026-12-02 — Acquisition infrastructure

- RAD-P02-002: Local configuration PASS.
- RAD-P03-002: CHIME/FRB connectivity PASS.
- RAD-P04-001: Persistent SQLite archive PASS.
- RAD-P04-002: First scientific acquisition PASS.
- RAD-P04-003: Idempotent replay PASS.
- RAD-P04-004: Isolated failure recovery PASS.
- RAD-P05-001: Persistent pagination PASS.
- RAD-P05-002: Automatic resumption PASS.
- RAD-P05-003 — Checkpoint recovery PASS

Canonical archive:
- 10 scientific observations.
- 10 native scientific records.
- 3 original raw payloads.
- 6 successful fetch runs.
- 20 observation provenance links.
- Next required page: 3.

Simulated failures and synthetic records were
restricted to isolated temporary databases.

Full catalog acquisition remains pending.
Provider redistribution license and explicit
request-rate limits remain unresolved.
Continuous acquisition remains disabled.

## 2026-12-02 — Complete historical catalog

- RAD-P06-001: Download preflight PASS.
- RAD-P06-002: Complete download PASS;
  strict JSON compatibility initially FAIL.
- RAD-P06-003: Normalization and compatibility PASS.
- RAD-P06-004: Complete catalog ingestion PASS.
- RAD-P06-005: Complete catalog replay PASS.
- RAD-P07-001: Scientific baseline PASS.
- RAD-P07-002: Extreme-value investigation PASS.
- RAD-P08-001: Operational health reporting PASS.

### Canonical archive

- Catalog: CHIME/FRB Catalog 2.
- Version: 20251231.
- Publication: 2026-01-14.
- Observation coverage: 2018-07-25 to 2023-09-15.
- Scientific rows: 5045.
- Distinct detected events: 4539.
- Repeating sources: 83.
- Raw payloads: 4.
- Successful fetch runs: 7.
- Verified provenance links: 5065.
- Complete published catalog coverage: 100%.

Raw catalog SHA-256:
97a1f129feb512a27ceb2305aea8b08d67848989e98092aedb0acd32a1743964

Database SHA-256:
d68a40c0912c9cc0b3652ebf9888e66f147d08b133a5bcef216df054df7fbf7a

Normalization version: chime-json-v1.

13999 NaN values converted to null.
13258 integral floating-point values normalized.
All ten previously acquired API observations
matched exactly after normalization.

Complete catalog replay left the canonical
database byte-for-byte unchanged.

### Scientific review

Quality-filtered rows: 4606.
Provider exclusion flag and sidelobe flag applied.
Extreme measurements retained as descriptive
review items, not confirmed anomalies.

### Operational health

Project usage: 23.8 MiB at health audit.
Filesystem free space: 249.37 GiB.
All four raw payloads verified.
Database and foreign key integrity PASS.
No operational warnings.

### Git initialization

- RAD-GIT-001: Git 2.48.1 available.
- RAD-GIT-002: Local repository initialized.
- Branch: main.
- Scientific data exclusion tests PASS.
- Author identity and remote setup pending.

Continuous acquisition remains disabled.

## 2026-12-03 — Monitoring and Outrigger development

### Runtime conditions

Pavilion has been booted into SableLinux intermittently.
No overnight radio astronomy acquisition occurred.
Continuous operation is not yet established.

Z890 Kubuntu unavailable through VPN.
GitHub credentials inaccessible.
Remote Git work deferred.

### Verified engineering milestones

- RAD-P08-002: Session readiness PASS.
- RAD-P09-001: Local backup and actual restoration PASS.
- RAD-P10-001: Remote CHIME inventory monitoring PASS.
- RAD-P10-002: Catalog comparison PASS.
- RAD-P10-003: Synthetic revision detection PASS.
- RAD-P11-001: Local terminal monitor PASS.
- RAD-P11-002: Live comparison and repeated display PASS.
- RAD-P12-001: Persistent scheduling logic PASS.
- RAD-P13-001: Outrigger preflight PASS.
- RAD-P13-002: Complete Outrigger acquisition PASS.
- RAD-P13-003: Temporary schema migration PASS.
- RAD-P13-004: Temporary ingestion and replay PASS.
- RAD-P13-005: Compatibility audit PASS.
- RAD-P13-006/007: Compatibility inspection completed.
- RAD-P13-008: PARTIAL; complete regression output unavailable.

### Local recovery snapshot

/home/sable/radio-backups/snapshots/20261203T195315464576Z/

Archive SHA-256:
ba05cdc654d52db9dfaad9b51e1368551bc58671276cb09167bbd231a471dd79

Actual restoration verified.
Same-machine backup only.
Snapshot predates Outrigger acquisition.

### Monitoring infrastructure

Implemented scripts:

- chime_monitor.py
- chime_compare.py
- radio_scheduler.py
- radio_watch.py
- radio-watch.sh

Two successful remote inventory checks.
Identical inventory payload hashes.
Five advertised catalog families.
No inventory changes detected.

Synthetic revision tests passed for unchanged inventories,
new versions, metadata revisions, additions and removals.

Scheduler remains in planning mode.

Provisional intervals:

- Display: 30 seconds.
- Health verification: 3600 seconds.
- Remote inventory: 86400 seconds.
- Failure retry: minimum 3600 seconds.

Persistent timestamp-based scheduling validated.
Automatic execution remains disabled.

### Outrigger Catalog 1

Version: 2502.11217v2.

Complete acquisition: 83 events.

- 23 event IDs overlap Catalog 2.
- 60 event IDs absent from Catalog 2.
- 4599 combined distinct acquired event IDs.
- 166 optical host candidate entries.
- 21 Gold-class associations.
- 9 Silver-class associations.
- 53 without Gold/Silver classification.
- 31 primary candidate spectroscopic redshifts.
- 71 primary candidate photometric redshifts.
- 15 persistent radio luminosity upper limits.
- 2 numeric persistent radio luminosities.

Full raw payload SHA-256:
09444117d894b83e45430a99e2a32cebd4989bc6fd84f8439b02f5a7def1d407

Schema version 2 tested in temporary database only.

Proposed additional tables:

- radio_localizations
- localization_links
- optical_host_candidates
- persistent_radio_measurements
- cross_catalog_links

Temporary ingestion produced 83 localizations,
166 host candidate entries, 17 luminosity entries,
86 localization provenance links and 26 cross-catalog
sub-burst links.

Complete replay inserted zero additional records.
Temporary database remained byte-for-byte unchanged.

Canonical migration NOT PERFORMED.

### Expanded scientific objectives

Prioritize optical-radio cross-correlation involving
interesting Rubin objects and existing research targets.

Support cumulative retrospective archive searches,
uncertainty-aware positional matching, temporal matching,
host association assessment and physically justified
detectability estimates.

Prioritize extragalactic transients and unusual
astrophysical sources.

Investigate distant Solar System bodies using radio,
millimeter and submillimeter data only when physically
justified. Internally heated distant planets may warrant
special consideration.

Maintain independent Rubin and radio canonical archives.

### Resumption point

RAD-P13-008 compatibility regression verification.

Next:

1. Verify all six compatibility patches.
2. Test monitoring against temporary schema-2 archive.
3. Create fresh recoverable pre-migration snapshot.
4. Apply canonical schema migration.
5. Perform production Outrigger ingestion and replay.
6. Validate schema-aware operational monitoring.
7. Continue persistent monitoring and reporting development.
8. Develop Rubin-directed radio counterpart searches.

GitHub authentication and remote push remain deferred.

Continuous acquisition remains disabled.

### Final compatibility verification — 2026-12-03 15:21 EST

RAD-P13-008: PASS for observed schema-1 regression results.

- Compatibility patches installed.
- All three acquisition schema guards accept versions 1 and 2.
- Local health reporting PASS.
- Catalog comparison operational.
- Terminal monitoring operational.
- Canonical database checksum unchanged.
- Automatic acquisition remains disabled.

Validation log:
logs/schema-compat-20261203T201848Z.log

Full bulk replay diagnostics remain available in the local log.
Schema-2 operational compatibility remains NOT TESTED.

This entry supersedes the earlier PARTIAL status.

Next session begins with temporary schema-2 operational
validation, followed by a fresh recovery snapshot and,
subject to successful validation, canonical migration.

## 2026-12-04 — Repository establishment

Established black-vajra/radio-astronomy on GitHub.
Published the initial 18-file engineering baseline
containing 4764 lines of source and documentation.

Scientific archives, raw payloads, generated reports,
runtime state and credentials remain outside Git.

The Pavilion remains the authoritative acquisition
host. Z890 integration is the next infrastructure
milestone. Existing scientific validation gates
remain unchanged.
