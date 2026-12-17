# Radio Astronomy / Optical SETI Research

## Coordinated scientific mission

Established: 2026-12-06.

Radio Astronomy / Optical SETI Research conducts
independent, reproducible astronomical research using
publicly accessible observatory data, scientific archives
and independently validated supplemental evidence.

The project contributes to a coordinated scientific
mission investigating:

- Extraterrestrial life and intelligence.
- Radio SETI, optical SETI and technosignatures.
- Exoplanets, exomoons and potentially habitable worlds.
- Astrobiology and biosignatures.
- Interstellar and potentially intergalactic objects.
- Undiscovered planetary bodies and Planet Nine.
- The outer solar system, icy moons and Titan.
- Radio, optical, millimeter and submillimeter astronomy.
- Optical and laser communications.
- Pulsars, astronomical timing and navigation.
- Fast radio bursts and unusual astronomical phenomena.

The project assumes primary responsibility for broader
external observatory API integration, scientific archive
acquisition, public catalogue acquisition and longitudinal
multi-observatory evidence preservation.

Rubin/Fink acquisition remains the responsibility of
the independent Rubin Observatory Data Analysis project.

Scientific infrastructure cybersecurity research remains
the responsibility of CISI, with ASTROSEC as its central
analytical focus.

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

## Scientific evidence standards

Distinguish:

- Confirmed observations.
- Validated associations.
- Candidates.
- Scientific interpretations.
- Hypotheses.
- Speculation.
- Qualified non-detections.
- Unavailable evidence.
- Conflicting evidence.

Preserve original scientific measurements, provider
identifiers, native time scales, observation epochs,
measurement uncertainties and acquisition provenance.

Do not interpret positional coincidences as confirmed
physical associations.

Do not interpret catalogue stability as absence of new
astronomical events.

Metadata discovery and successful API connectivity are
not equivalent to scientific-data ingestion.

Non-detection requires documented observing coverage
and appropriate sensitivity.

Missing metadata is not evidence of astronomical novelty.

Security incidents do not establish corruption of
specific scientific observations without supporting
evidence.


## Primary operational responsibilities

The Pavilion, sable-hp, remains the authoritative
acquisition, monitoring, raw preservation and indexing
environment.

Z890 provides the intended computational analysis,
statistical investigation, spectral processing and
multi-wavelength correlation environment.

Pavilion acquisition must operate independently
of Z890 availability.

The planned Z890 transition from Kubuntu to SableLinux
does not authorize changes to Pavilion acquisition
infrastructure.

## Immediate engineering objectives

Preserve the established RAD-P23 acceptance gates:

1. Verify repository state and recovery snapshots.
2. Inventory existing provider scripts and prototypes.
3. Validate canonical database schema and migration history.
4. Diagnose monitor restart behavior and missing timers.
5. Complete CHIME catalogue ingestion.
6. Establish reusable provider adapter architecture.
7. Implement one non-CHIME provider end-to-end.
8. Validate transactional ingestion, replay and recovery.
9. Validate independently transferable scientific exports.
10. Enable recurring acquisition only after appropriate tests.

Do not modify scientific acceptance criteria merely
because the coordinated research mission has expanded.

## External observatory research

Preserve existing validated discovery and query work
involving CHIME, ALMA, ASKAP/CASDA, Gaia, MAST, NRAO,
VizieR, NASA CDAWeb, Voyager and New Horizons.

Additional observatory integrations, including Euclid
and JWST archival research, require scientific
justification, provider access validation, acquisition
controls and reproducible evidence preservation.

Do not automatically initiate new provider downloads.

## References

- [Architecture](ARCHITECTURE.md)
- [Engineering state](ENGINEERING_STATE.md)
- [Data sources](DATA_SOURCES.md)
- [Development journal](DEVELOPMENT_JOURNAL.md)


## Rubin-directed counterpart and SETI support — 2026-12-16

Prioritize bounded, scientifically justified optical–radio corroboration and SETI-related survey work under the existing complementary evidence mission. Daily Rubin reviews (morning, afternoon and evening) will propose a small number of targets or explicitly report none. The Radio Astronomy project evaluates referrals independently; this is a prioritization objective, not removal of other established objectives or authorization for new scheduled acquisition.

Architecture follows the [cross-project evidence specification](CROSS-PROJECT-EVIDENCE.md):

1. Accept a versioned target-referral record containing canonical string IDs, source-report generation, optical reason, coordinates/frame/epoch/uncertainty, relevant time window and spectral range, scientific question, and resource budget. Missing identity/coordinate metadata blocks observational searches until resolved.
2. Consult the provider registry and existing archive inventories first. Record candidate facility/collection, metadata/coverage/availability, frequency, epoch, angular resolution, sensitivity, access, and adapter maturity. Separate a proposed source from a verified relevant observation. Use targeted, bounded queries with positive controls and recorded provenance; no general open-ended surveys on behalf of a single target.
3. Evaluate evidence with uncertainty-aware positional/temporal association, beam and blending checks, spectral/physical plausibility, independent catalog and image controls, and physically justified detectability estimates. A qualified non-detection requires verified coverage and usable sensitivity. Moving objects require ephemerides at the relevant observation epoch; no expansion of Rubin's restricted campaign. Do not equate unusual variability or a counterpart with a technosignature.
4. Return a versioned evidence/limitation package and decision (validated association, candidate association, qualified non-detection, unavailable coverage/metadata, acquisition failure, or conflicting evidence) to Rubin. Deduplicate unchanged referrals and retain revision history. Preserve original evidence and provenance; no automatic reclassification.
5. Keep authoritative acquisition on the Pavilion; independent analysis on Z890. No shared live SQLite dependency. Start with manual, bounded evaluations, then implement and validate approved adapters/exporters; no new services or timers until separately authorized. Future local inference can synthesize and propose referrals from validated structured reports but cannot manufacture measurements or independently authorize acquisition.

## Coordinated interstellar-object archival research — 2026-12-17

Manual RAD-ATLAS-001 accepted for the separately scoped 3I/ATLAS pilot; [verified checkpoint](checkpoints/2026-12-17-RAD-ATLAS-001.md). Proposed RAD-ATLAS-002: bounded public JWST X1D acquisition and target/background spectroscopy, GBT intermediate-resolution on/off comparison with interference controls, separately budgeted high-resolution SETI processing, and reusable tested range-header and evidence-export adapters. Keep original measurements, traceable epochs, coverage, sensitivity, uncertainty, access status and resource ceilings. Require positive controls and consistent replay evidence before recurring operation. Other interstellar objects are proposed future work subject to scope approval; no new acquisition, services, database migration, scheduling or repository merger authorized by this documentation.
