# RadioAstronomyDataAnalysis

Independent, reproducible public-data radio astronomy research.

## Hardware responsibilities

- HP Pavilion `sable-hp`: authoritative acquisition, raw preservation,
  indexing, monitoring and lightweight triage.
- Z890: later computational analysis, statistical investigation,
  spectral processing and optical-radio cross-matching.

Acquisition must operate independently of the Z890.

## Current implementation

- CHIME Catalog 2: 5,045 observations archived.
- CHIME remote inventory comparison: operational prototype.
- CHIME Outrigger ingestion: experimental prototype; canonical
  production integration remains incomplete.
- ALMA, ASKAP/CASDA, Gaia, MAST, NRAO and NASA CDAWeb:
  successful public-service discovery and metadata/query experiments.
- Voyager and New Horizons: public scientific dataset discovery.
- No verified recurring multi-observatory acquisition system.

See docs/ENGINEERING_STATE.md for implementation status,
docs/DATA_SOURCES.md for provider status,
docs/ARCHITECTURE.md for the target design,
and docs/DEVELOPMENT_JOURNAL.md for chronological evidence.

## Engineering priorities

1. Stabilize canonical acquisition and monitoring.
2. Complete CHIME catalog ingestion.
3. Establish reusable provider adapters.
4. Integrate additional observatories incrementally.
5. Validate backup, recovery and scheduled operation.
6. Introduce independent Z890 scientific analysis.

Discovery, connectivity and metadata queries must never be
misrepresented as completed scientific-data ingestion.
