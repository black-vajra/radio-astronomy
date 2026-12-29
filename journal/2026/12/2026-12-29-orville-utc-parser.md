# 2026-12-29 — Orville UTC parser interoperability correction

## Failure

The deployed Orville metadata correlation engine accepted UTC
timestamps using a Z suffix but failed when supplied equivalent
timestamps using an explicit +00:00 offset.

The failure occurred during Astropy Time input-format inference.

No astronomical observation epoch was incorrect.

## Correction

Accept explicitly identified UTC timestamps in both representations.

Remove only the recognised UTC suffix at the Astropy parsing
boundary and explicitly select format=isot and scale=utc.

Reject timestamps without an explicit UTC representation,
including non-zero offsets.

Preserve the original timestamps and fractional-second precision.

## Validation

Two preserved Rubin correlation requests were processed:

- Z-suffixed UTC timestamps: PASS
- Explicit +00:00 UTC timestamps: PASS

Both produced identical scientific comparison results:

- Candidate objects: 2
- Optical observation epochs: 6
- Radio stations: 3
- Comparisons: 18
- OUTSIDE_SCREENING_ELEVATION: 18

Invalid-input rejection tests:

- Missing UTC designation: PASS
- Non-zero UTC offset: PASS

Scientific status remains METADATA_SCREENING_ONLY.

No radio counterpart or qualified non-detection was established.

## Deployment

Validated receiver deployed atomically to the existing Orville
correlation executable location.

Original executable preserved as a rollback copy.

The complete corrected executable and SHA-256 manifest are
preserved under:

updates/2026-12-29/orville-utc-parser/

No archive schema, acquisition timer, scientific acceptance
criterion or canonical observation was modified.

## Reporting implications

Cross-project UTC exchange must preserve observation instants,
precision and native time-scale distinctions.

Producer-side normalisation and independent Rubin watchlist
fallback remain separate follow-up engineering objectives.
