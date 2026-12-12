# Coordinated data-source responsibilities

Established: 2026-12-06.

Radio Astronomy is responsible for broader external
astronomical observatory API integration, scientific
archive acquisition and longitudinal evidence preservation
under the coordinated research mission.

Existing provider work remains preserved.

## Provider evidence maturity

Distinguish:

- Provider identified.
- Connectivity verified.
- Interface or schema discovered.
- Metadata query validated.
- Scientific product acquired.
- Scientific product independently validated.
- Canonical ingestion validated.
- Replay and recovery validated.
- Recurring acquisition validated.

Do not describe a provider as operational solely
because its API responds or a metadata query succeeds.

## Existing research priorities

Preserve CHIME, ALMA, ASKAP/CASDA, Gaia, MAST,
NRAO, VizieR, NASA CDAWeb, Voyager and New Horizons
research and engineering evidence.

Preserve the unpublished Gaia, MAST and virtual
observatory coverage prototypes for later review.

External provider integrations require scientific
justification, documented access conditions,
appropriate request limits, provenance preservation
and independently validated acquisition controls.

## Euclid transition

The existing Euclid installation on Kubuntu pots
remains operational under Rubin until a separately
authorized and validated transfer of acquisition
responsibility.

No new Euclid acquisition deployment is authorized
by this documentation reconciliation.

## Scientific evidence requirements

Provider metadata, catalogue associations, coverage
information, qualified non-detections and acquired
measurements must remain explicitly distinguishable.

Preserve native source identifiers, observation
epochs, coordinate frames, time scales, units,
uncertainties, quality flags and provenance.

---

The earlier provider inventory follows.

---

# Data Source Registry

Status reflects experiments completed by 2026-12-06.
Connectivity does not imply production ingestion.

| Source | Verified work | Production status |
|---|---|---|
| CHIME Catalog 2 | 5,045 records archived | PARTIAL |
| CHIME Outriggers | 83-record ingestion prototype | PARTIAL |
| CHIME Baseband Catalog 1 | Inventory discovered | NOT INGESTED |
| CHIME Repeaters | Inventory discovered | NOT INGESTED |
| CHIME Catalog 1 | Inventory discovered | NOT INGESTED |
| ALMA | TAP, candidate coverage, characterization | METADATA ONLY |
| ASKAP/CASDA | TAP, schemas, EMU/RACS queries | METADATA ONLY |
| Gaia | ARI TAP and candidate query | QUERY PROTOTYPE |
| MAST | Archival queries and candidate coverage | METADATA ONLY |
| NRAO | TAP and ObsCore schema | METADATA ONLY |
| NASA CDAWeb | Observatory and dataset discovery | METADATA ONLY |
| Voyager | PWS variables and original-file discovery | METADATA ONLY |
| New Horizons | SWAP/PEPSSI datasets and variables | METADATA ONLY |
| VizieR | Connectivity attempts timed out | BLOCKED |
| TNS | Not yet validated | NOT TESTED |
| CIRADA | Not yet independently validated | NOT TESTED |
| LOFAR | Not yet validated | NOT TESTED |
| Breakthrough Listen | Not yet validated | NOT TESTED |

## CHIME remote inventory

| Catalog | Remote records | Canonical archived |
|---|---:|---:|
| catalog2 | 5,045 | 5,045 |
| outriggers1 | 83 | 0 |
| basecat1 | 140 | 0 |
| repeaters | 25 | 0 |
| catalog1 | 600 | 0 |

Remote inventory checks returned identical payload hashes
in five successful checks. This establishes no inventory
revision during those checks, not absence of new live events.

## Candidate cross-correlation experiments

Rubin candidate 170666303755911200:

- ALMA: four products returned.
- CASDA EMU and RACS-Mid: no sources within 60 arcseconds.
- Gaia ARI: four sources within 60 arcseconds; one within
  10 arcseconds, at approximately 0.046 arcseconds.
- MAST: 29 archival observations returned.

These are positional/archive matches, not confirmed physical
associations.

## NASA heliophysics

CDAWeb discovery identified:

- 42 Voyager 1 datasets.
- 24 New Horizons datasets.
- Voyager 1 and Voyager 2 PWS low-frequency datasets.
- New Horizons SWAP solar-wind and PEPSSI particle datasets.

A Voyager 1 PWS file for June 1, 2026 was identified.
No scientific file download was performed.

## Next validation requirements

For every provider establish official documentation, access policy,
rate limits, schema, pagination, stable identifiers, revision
behavior, observation coverage, retrieval timestamps, payload
checksums and repeatable ingestion before production activation.

No bulk spectral or image acquisition without explicit
selection and storage policies.

## December 12 provider reconciliation

CHIME recurring inventory monitoring is operational.

Breakthrough Listen APF and GBT product acquisition
is demonstrated through existing preserved holdings.

Full scientific validation, reusable provider adapters
and recurring multi-provider acquisition remain pending.

See:

- [Scientific inventory](SCIENTIFIC-INVENTORY.md)
- [Provider access registry](PROVIDER-ACCESS-REGISTRY.md)
