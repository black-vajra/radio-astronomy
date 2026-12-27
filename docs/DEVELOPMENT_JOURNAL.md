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

## 2026-12-05/06 — Multi-observatory discovery and architecture checkpoint

Host: sable-hp
Project: /home/sable/radio-live
Work initiated through SSH from Kubuntu Z890.

### CHIME inventory and operations

Observed canonical schema version 1:
- 5,045 observations.
- 5,045 source records.
- 4 raw payloads.
- 9 fetch runs.
- 5,070 observation links.
- One registered catalog release.

Remote inventory:
- Catalog 2: 5,045.
- Outriggers: 83.
- Baseband: 140.
- Repeaters: 25.
- Catalog 1: 600.

Five successful inventory checks had identical payload hashes.
No inventory changes were detected.

Automatic acquisition remained disabled. Remote polling was
disabled. No timers were listed. The experimental monitor
service reported auto-restart with RestartUSec=1d.

Conclusion: the current catalog archive is intact, but recurring
scientific acquisition is not operational. Catalog inventory
stability does not establish absence of newly observed FRBs.

### Recovery

A compressed project snapshot was created under the user's
radio-backups snapshot directory. SHA-256 verification,
restored-file comparison and restored SQLite integrity checks
were reported successful. Canonical database checksum remained
unchanged.

### ALMA

Anonymous TAP preflight succeeded.
Positive-control coverage returned 20 products.
Rubin candidate 170666303755911200 returned four products.
Four observation identities were characterized, including
Band 7 products associated with proposal 2012.1.00602.S.
No scientific products downloaded.

### ASKAP / CASDA

Anonymous TAP connectivity and schema discovery succeeded.
200 table entries were returned, with possible truncation.
Priority scientific schemas and 203 column definitions were
retrieved.
EMU and RACS-Mid positive controls recovered.
No matching catalog sources were returned within 60 arcseconds
of the Rubin candidate.
No images downloaded.

### Gaia

Initial endpoint returned HTTP 503.
Alternative ARI TAP service succeeded.
Candidate query returned four sources within 60 arcseconds.
One source was approximately 0.0459 arcseconds away.
This is a positional match requiring astrometric and scientific
validation, not a confirmed physical association.

### MAST

Positive-control and candidate archival queries succeeded.
Candidate region returned 29 observations, including TESS,
SDSS, Pan-STARRS, GALEX and HLSP records.
No scientific products downloaded.

### NRAO and VizieR

NRAO anonymous TAP and ObsCore schema discovery succeeded.
Subsequent metadata query timed out.
VizieR schema request timed out.
These remain incomplete.

### NASA CDAWeb, Voyager and New Horizons

NASA observatory inventory initially required parser correction.
The corrected inventory returned 72 observatory groups.

Voyager dataset discovery:
42 Voyager 1 datasets.
PWS low-frequency dataset variables identified.
A Voyager 1 PWS original CDF file for June 1, 2026 was identified.
No file downloaded.

New Horizons dataset discovery:
24 datasets, including SWAP solar-wind and PEPSSI particle
measurements extending into 2025.
Scientific variables were identified.
No scientific data downloaded.

### Scientific opportunities

Preserve candidate-area archival coverage for later
cross-correlation. Preserve Voyager and New Horizons dataset
identifiers for future heliophysics research.

Do not treat metadata discovery as scientific acquisition.
Do not interpret positional matches as physical associations.
Do not describe catalog stability as absence of new events.

### Engineering decisions

Suspend additional provider discovery temporarily.
Prioritize acquisition reliability and reusable architecture.
Prefer one authoritative acquisition database unless schema
inspection demonstrates a clear need for separation.
Keep immutable provider payloads and versioned analysis outputs.
Do not enable unattended acquisition before manual recovery
and idempotency tests pass.

### Next session — RAD-P23

1. Verify Git state, documentation and backups.
2. Inventory all scripts, configurations and provider prototypes.
3. Inspect canonical database schema and migration history.
4. Diagnose monitor auto-restart and absence of timers.
5. Complete CHIME catalog ingestion.
6. Define reusable provider adapter interface.
7. Implement one non-CHIME provider end-to-end.
8. Validate transactional ingestion, replay, recovery and exports.
9. Only then enable and validate recurring acquisition.

No claim of production multi-observatory acquisition is made.


## 2026-12-06 — Coordinated scientific mission reconciliation

### RAD-RECON-001: Repository and runtime baseline

Authenticated GitHub access independently verified.

Repository:
black-vajra/radio-astronomy

Pre-reconciliation HEAD:
ebfc066d516e2a9701cacad62b5e1f353e104a43

Local and remote committed history synchronized.

Runtime verified on sable-hp:

- SableLinux kernel 6.16.1-sable-beta1-test1.
- Python 3.13.7.
- SQLite 3.47.0.
- Approximately 250 GiB available storage.
- Approximately 26 MiB project footprint.

### RAD-RECON-002: Scientific archive validation

Verified 2026-12-06T16:14:20Z.

- Canonical schema version: 1.
- Observations: 5045.
- Native source records: 5045.
- Observation provenance links: 5070.
- Registered raw payloads: 4.
- Fetch runs: 9.
- SQLite quick_check: PASS.
- Foreign-key violations: zero.

No active acquisition processes or matching recurring
acquisition timers were detected.

User systemd bus accessible after explicitly supplying
the runtime environment variables.

User lingering remains disabled.

Two existing same-machine recovery snapshots identified.
Independent physical backup protection remains unverified.

### Unpublished provider development preserved

The following three scripts remain untracked and
outside the documentation reconciliation commit.

scripts/gaia_query.py:
571f0cb3bf86a3c1d49982e86a6fb5ae7c6ff064ad333cbde5a52abd0f13b865

scripts/mast_query.py:
20ab39216664993a17663d1fee84fafca9fe1caa72e2f7c112abaa1fa52db663

scripts/vo_coverage.py:
97236a3665eb6dedc1df172c96bdae9da852ab1b2046c0a8220f073741af2b67

### Scientific mission

Reconciled Radio Astronomy responsibilities with
Rubin Observatory Data Analysis and CISI/ASTROSEC.

Expanded the documented research mission to include
radio and optical SETI, technosignatures, broader
external observatory acquisition and multi-observatory
scientific evidence research.

Preserved existing CHIME investigations, provider
experiments and RAD-P23 engineering acceptance gates.

Rubin/Fink acquisition remains independent.

The existing Euclid installation on pots remains
operational pending a separately authorized transfer.

### Foundational documentation

Updated:

- README.md
- docs/ARCHITECTURE.md
- docs/ENGINEERING_STATE.md
- docs/DATA_SOURCES.md
- docs/DEVELOPMENT_JOURNAL.md

Created:

- docs/OBJECTIVES.md

No scientific software, database schemas, acquisition
services or scheduled operations were modified.

Cross-project evidence interfaces, integrity and recovery
requirements, repository-backed ChatGPT resources and
publication validation remain pending.

### Cross-project scientific evidence specification

Retrieved the published Rubin specification 0.1
through authenticated GitHub access.

Compatibility baseline:
bf44b4cc84e77717ba79f256be389816fcf24f44

Defined Radio Astronomy evidence production,
targeted acquisition requirements, independent
Z890 analysis exports and CISI/ASTROSEC evidence
consumption requirements.

Preserved the common evidence envelope, manifest
requirements and scientific evidence classifications.

Specification:
docs/CROSS-PROJECT-EVIDENCE.md

These remain proposed requirements, not implemented
acquisition or transport dependencies.

No scientific software, databases or services changed.

### Integrity and recovery reconciliation

Documented verified scientific archive integrity,
existing local recovery snapshots and outstanding
independent backup requirements.

Preserved the planned Z890 SableLinux transition
without relocating Pavilion acquisition.

Prepared repository-backed ChatGPT project instructions
and reusable engineering continuation resources.

Created:

- docs/INTEGRITY-AND-RECOVERY.md
- chatgpt/PROJECT_CARD.md
- chatgpt/INITIAL_PROMPT.md

No scientific databases, acquisition services,
storage devices or provider scripts were modified.

Final publication validation remains pending.

## 2026-12-12 — Operational and scientific reconciliation

Completed Pavilion monitoring audit, journal access
correction, longitudinal response analysis, provider
metadata discrepancy characterization, APF and GBT
product inventory, Bitshuffle dependency resolution,
and Z890 workstation readiness assessment.

222 monitoring reports were examined. Eleven HTTP 200
responses contained degraded metadata and two requests
failed. Original payloads were preserved and the
canonical database remained unchanged during all runs.

Eight optical FITS products and ten radio HDF5 products
were fingerprinted. All radio products passed
representative numerical decoding after installation
of hdf5plugin in the Pavilion virtual environment.

Three unpublished provider prototypes remain preserved.

The repository baseline was synchronized between the
Pavilion, Z890 and GitHub before documentation work.

Scientific analysis remains pending.

Complete evidence and continuation:
[December 12 checkpoint](checkpoints/2026-12-12.md).


## 2026-12-16 — Rubin-directed daily follow-up architecture

Rubin morning publication 20261216T141614703029Z is the initial reporting input. Adopt a standing daily-referral section across morning, afternoon and evening reviews: a small number of scientifically justified targets, or explicit none. The revised [scientific objectives](OBJECTIVES.md) support the existing [cross-project evidence interface](CROSS-PROJECT-EVIDENCE.md) and provider registry. Maintain independent Pavilion acquisition and Z890 analysis. Prefer SETI-related survey work and targeted support of Rubin candidates; do not broaden provider acquisition indiscriminately.

### Initial bounded review queue (proposals, not acquisition authorization)

- **171193975370678326 (g):** existing Pavilion priority, not a duplicate new request. Rubin variability shortlist rank 9; three nights/visits, 18,758.4 nJy difference-flux range. Validate optical coordinates, uncertainties, flags and identity. Consider existing ASKAP/CASDA and NRAO archive/continuum sources after verifying coverage, resolution, epoch and sensitivity. No radio association established.
- **170666303755911200 (i):** previously documented ALMA coverage metadata (four products including Band 7, proposal 2012.1.00602.S); prior ASKAP catalog query returned no matches within 60 arcsec. Rubin rank 8, four nights/six visits, 7,673.7 nJy range. Recover provider-native identifiers, verify actual footprint, product/access and sensitivity, then propose a bounded millimetre-product evaluation. No science products were downloaded in that prior ALMA pilot; no-match alone is not non-detection.
- **313853517411385444:** new referral lead, four represented overnight detections; u-band historical rank 4 (3 nights, 10 visits, 18,001.6 nJy range) and i-band shortlist (3 nights, 8 visits, 75,513.6 nJy range). Optical identity, quality, coordinates and uncertainties are prerequisites. If scientifically warranted, evaluate radio continuum metadata in the existing registry before proposing product acquisition. No new physical classification or radio counterpart is established.

All coordinates must come from validated optical evidence, not IDs. Re-evaluate only on materially new evidence; no claim that any of these targets is a technosignature. CHIME FRB association requires appropriate event timing and localization, not a generic continuum search. Breakthrough Listen data may be considered only where actual relevant target coverage and observing setup are verified. No new queries, scientific data downloads, database changes, adapters, timers or services were initiated by this journal update.

### Implementation direction

Proposed portable referral manifest with exact string IDs and source generation; provider-first coverage screening; bounded query/access control; uncertainty-aware positional/temporal association and sensitivity review; qualified negative results only with demonstrated applicable coverage; checksummed raw/evidence package and optional independent import into Rubin; local-inference-assisted reporting with deterministic evidence and human authorization. Keep daily output concise, include provider maturity and missing prerequisites, and explicitly state when no target is appropriate.

## 2026-12-17 — RAD-ATLAS-001 coordinated investigation

Pavilion morning health and CHIME monitoring passed (24/24 hourly and 48/48 half-hour reports); complete 5,045-record published catalog preserved; three unpublished provider prototypes unchanged. 3I/ATLAS manual pilot completed: 18/18 GBT headers, MAST 13145 public metadata (192 products), 13,561 verified Horizons epochs after offline reconciliation, 391,468 Rubin measurements screened, no positional leads, and a 7.6 MiB unified package with verified checksums. No complete radio/infrared observational product downloaded; no qualified non-detection or independent technosignature conclusion. See [checkpoint and RAD-ATLAS-002 proposal](checkpoints/2026-12-17-RAD-ATLAS-001.md). Existing independent acquisition, database, service, storage and recovery policy unchanged.

## 2026-12-27 — RAD-SOUTH southern radio astronomy

Implemented independent ASKAP metadata monitoring and bounded
candidate-directed release acquisition on the Pavilion.
Validated authenticated scientific catalogue retrieval,
provider checksum verification, duplicate prevention and
independent acquisition reproducibility.

Established MWA public metadata connectivity and authenticated
MeerKAT metadata retrieval with automatic token refresh.

Detailed scientific and engineering acceptance, limitations and
outstanding deployment checks:
[2026-12-27 RAD-SOUTH checkpoint](checkpoints/2026-12-27-RAD-SOUTH.md).
