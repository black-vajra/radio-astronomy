# Cross-project scientific evidence interfaces

Established: 2026-12-06.
Specification version: 0.1.
Status: Proposed; implementation pending.

## 1. Compatibility and purpose

This specification defines Radio Astronomy's
responsibilities within the coordinated evidence
exchange architecture shared with Rubin Observatory
Data Analysis and CISI/ASTROSEC.

Compatibility baseline:

Repository: black-vajra/rubin-fink-astronomy.

Commit:
bf44b4cc84e77717ba79f256be389816fcf24f44

Reference:
docs/CROSS-PROJECT-EVIDENCE.md

The Rubin specification was independently retrieved
through authenticated GitHub access during reconciliation.

Future shared interface changes require coordinated
review and explicit schema-version management.

## 2. Operational independence

Radio Astronomy remains independently responsible for:

- External astronomical observatory acquisition.
- Radio astronomy acquisition and monitoring.
- Radio and optical SETI evidence acquisition.
- Public scientific catalogue acquisition.
- Original provider payload preservation.
- Scientific indexing and longitudinal monitoring.
- Validated scientific evidence production.

The Pavilion, sable-hp, remains the authoritative
acquisition and indexing environment.

The Z890 remains the intended computational analysis
and scientific correlation environment.

No shared live database or mandatory operational
dependency is established between projects.

## 3. Evidence production modes

### Longitudinal acquisition

Maintain independently scheduled scientific catalogue
monitoring and archive acquisition where validated.

Preserve original provider releases, revisions,
acquisition histories and conflicting evidence.

### Targeted acquisition

Support specific scientific research objectives,
including Rubin candidate investigations.

A future targeted acquisition request should identify:

- Request and target identifiers.
- Requesting project.
- Scientific objective.
- Coordinates and reference frame.
- Observation epoch and time scale.
- Positional uncertainties.
- Search radius and justification.
- Desired observation time window.
- Relevant spectral ranges or passbands.
- Requested evidence categories.
- Acquisition limitations and resource budgets.

This request format is a proposed extension.
It is not an implemented shared interface.

No targeted request automatically authorizes
unbounded downloads or restricted-campaign expansion.

## 4. Common evidence envelope

Maintain compatibility with Rubin specification 0.1.

Each evidence record should provide:

- schema_version
- evidence_id
- evidence_type
- producer_project
- source_namespace
- source_record_id
- source_url
- created_utc
- retrieved_utc
- observation_time, where applicable
- native_time_scale, where applicable
- target_identifiers, where applicable
- payload
- measurement_uncertainty, where applicable
- evidence_status
- confidence_assessment
- limitations
- provenance
- revision
- supersedes, where applicable

Required and optional fields must be established
by the eventual machine-readable schema.

Large astronomical identifiers must use strings.

Preserve native time scales, coordinate frames,
observation epochs, measurement units and uncertainties.

Do not silently treat TAI, TT, TDB or native
astronomical time scales as UTC.

## 5. Evidence package manifest

The initial interchange mechanism uses proposed
versioned JSON evidence packages with manifests.

Each manifest should identify:

- Package identifier.
- Producer project.
- Creation timestamp in UTC.
- Schema version.
- Included evidence files.
- File lengths in bytes.
- SHA-256 fingerprints.
- Record counts.
- Upstream source references.
- Relevant access or redistribution restrictions.

Transport remains unspecified.

Manual package transfer is acceptable for
initial interface validation.

SHA-256 verifies consistency with a supplied manifest.
It does not authenticate the producer or independently
establish scientific validity.

Producer authentication requires separate validation.

## 6. Scientific evidence exported to Rubin

Supported evidence categories:

- Catalogue crossmatch.
- Astrometric measurement.
- Photometric measurement.
- Radio measurement.
- Optical measurement.
- Historical observation.
- Observatory coverage.
- Sensitivity assessment.
- Qualified non-detection.
- Candidate association assessment.

Where applicable, preserve:

- Observatory and instrument.
- Catalogue name and release.
- Native source identifiers.
- Coordinate reference frame.
- Observation epoch.
- Right ascension and declination.
- Positional uncertainties.
- Angular separation.
- Search radius.
- Frequency or optical passband.
- Measurement units.
- Flux and measurement uncertainty.
- Angular resolution.
- Survey coverage and sensitivity.
- Quality and blending flags.
- Association method.
- Known scientific limitations.

Preserve alternative and conflicting associations.

A positional coincidence is not automatically
a validated astronomical association.

Radio Astronomy exports evidence, not mandatory
Rubin classifications or discovery conclusions.

## 7. CISI / ASTROSEC evidence consumption

Supported defensive evidence categories:

- Observatory cybersecurity incident.
- Scientific archive or API disruption.
- Research software vulnerability.
- Instrumentation security concern.
- Scientific data integrity concern.
- Provenance or authenticity assessment.
- Infrastructure dependency assessment.
- Defensive mitigation advisory.
- Incident resolution or correction.

Preserve relevant advisory identifiers, affected
organizations, services, software versions,
incident time windows, primary evidence sources,
verification status and scientific limitations.

CISI intelligence may inform provider reliability,
archive integrity and defensive operational decisions.

Independently validate specific scientific impact.

An incident affecting an observatory does not establish
corruption of its scientific measurements.

Do not include credentials, exploit payloads,
unnecessary personal information or sensitive
infrastructure details in exchanged evidence.

## 8. Scientific evidence classification

Evidence availability and scientific interpretation
remain separate dimensions.

Availability states:

- Available evidence.
- Unavailable coverage.
- Unavailable metadata.
- Acquisition failure.
- Qualified non-detection.
- Conflicting evidence.

Scientific interpretation:

- Confirmed observation.
- Validated association.
- Candidate.
- Scientific interpretation.
- Hypothesis.
- Speculation.

Provider maturity must also remain explicit.

API connectivity, metadata discovery, product acquisition,
validated ingestion and recurring acquisition are
different engineering achievements.

Missing results do not establish non-detection.

Non-detection requires relevant documented coverage,
sensitivity and observing conditions.

Confidence assessments must identify their basis.

Do not invent numerical probabilities.

## 9. Provider adapter requirements

Future provider adapters should support:

- Documented provider identity and access conditions.
- Explicit acquisition parameters.
- Bounded request rates and resource budgets.
- Original response preservation.
- Response and schema validation.
- Provider-native identifiers.
- Transactional ingestion.
- Idempotent replay.
- Version and revision preservation.
- Failure and interruption recovery.
- Reproducible scientific exports.

Preserve provider-specific metadata and limitations.

A generic adapter framework must not discard
scientifically significant native information.

The existing CHIME acquisition architecture and
experimental provider scripts remain preserved.

No adapter implementation is authorized solely
by this specification.

## 10. Independent Z890 analysis exports

Radio Astronomy may provide independently
transferable scientific analysis packages to Z890.

Packages must identify the source acquisition
checkpoint, database or export schema, record
selection, provenance and relevant fingerprints.

Preserve immutable original evidence.

Derived analysis products must identify the
software version, parameters and input evidence
required for reproduction.

Do not require direct concurrent access to the
Pavilion's active canonical SQLite database.

The eventual Z890 analysis integration must
preserve Pavilion operational independence.

## 11. Validation requirements

Before operational implementation, establish tests for:

- Valid evidence packages.
- Unsupported schema versions.
- Missing required metadata.
- Incorrect file fingerprints.
- Duplicate evidence imports.
- Identifier precision.
- Conflicting evidence.
- Revised and superseded records.
- Observation time-scale handling.
- Failed and unavailable acquisitions.
- Coverage-qualified non-detections.
- Unauthenticated producer assertions.
- Interrupted or incomplete transfers.
- Preservation of canonical scientific data.

Invalid evidence should be quarantined with
recorded rejection reasons.

Provider restrictions must be respected before
scientific products are redistributed.

No automatic scientific reclassification is
authorized by evidence import alone.

## 12. Transitional Euclid subsystem

The existing Rubin-Euclid installation remains
operational on Kubuntu pots.

General-purpose external observatory acquisition
belongs to Radio Astronomy under the shared mission.

Transfer of Euclid acquisition responsibility requires
a separately reviewed and authorized migration.

Preserve existing catalogue evidence, observations,
coverage maps, raw responses, acquisition histories
and provenance.

No Euclid transfer is authorized by this specification.

## 13. Implementation status

The following remain proposed or unvalidated:

- Shared machine-readable evidence schemas.
- Evidence package exporters and importers.
- Targeted acquisition request interface.
- Generic provider adapter framework.
- Automated evidence transport.
- Producer authentication.
- Production Z890 analysis integration.
- CISI evidence consumption integration.
- Euclid acquisition responsibility transfer.

This specification does not authorize implementation,
database migration, automatic acquisition changes
or cross-project infrastructure modifications.

## References

- [Scientific objectives](OBJECTIVES.md)
- [Architecture](ARCHITECTURE.md)
- [Engineering state](ENGINEERING_STATE.md)
- [Data sources](DATA_SOURCES.md)
- [Rubin compatibility baseline](https://github.com/black-vajra/rubin-fink-astronomy/blob/bf44b4cc84e77717ba79f256be389816fcf24f44/docs/CROSS-PROJECT-EVIDENCE.md)
