# RadioAstronomyDataAnalysis

Independent, reproducible radio astronomy research
using publicly accessible scientific data.

## Hardware architecture

- HP Pavilion (sable-hp): canonical acquisition,
  archival storage, indexing and monitoring.
- Z890: advanced scientific analysis and visualization.
- RubinObservatoryDataAnalysis: independent project
  with future optical-radio cross-correlation.

## Current implementation

CHIME/FRB Catalog 2, version 20251231:

- 5045 scientific measurement rows.
- 4539 distinct detected events.
- 83 repeating sources.
- Complete published catalog coverage.
- Original response preservation using SHA-256.
- Provenance-aware SQLite archive.
- Transactional ingestion and deduplication.
- Resumable pagination and simulated failure recovery.
- Preliminary scientific analysis.
- Operational health reporting.

## Engineering commands

Run from the project root on the Pavilion:

    python3 -B scripts/radio_health.py
    python3 -B scripts/chime_baseline.py
    python3 -B scripts/chime_bulk_ingest.py

The bulk ingestion command replays the existing
historical catalog without external network requests.

## Scientific integrity

Unusual measurements are review targets,
not confirmed astronomical discoveries.

Preserve native measurements, uncertainties,
quality flags, observation timestamps,
publication dates and acquisition timestamps.

## Repository policy

Git tracks engineering infrastructure only.

Scientific databases, original provider payloads,
generated reports and runtime state are excluded.

Scientific data require independent backups.

## Implementation status

Historical acquisition: operational.
Continuous acquisition: not yet enabled.
Remote catalog monitoring: pending.
Additional providers: pending.
Z890 analysis: deferred.
Rubin integration: deferred.

## Primary scientific source

CHIME/FRB Catalog 2
https://chime-frb.ca/
https://arxiv.org/abs/2601.09399

Data DOI: 10.11570/25.0066

Provider redistribution licensing and explicit
API rate limits remain under investigation.
