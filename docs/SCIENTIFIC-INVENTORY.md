# Scientific observational inventory

Checkpoint: 2026-12-12

## CHIME/FRB

Canonical holdings:

| Catalogue | Published rows | Canonical integration |
|---|---:|---|
| Catalog 2 | 5045 | Complete documented release |
| Catalog 1 | 600 | Pending |
| Baseband Catalog 1 | 140 | Pending |
| Outrigger Catalog 1 | 83 | Experimental |
| Repeaters Catalog | 25 | Pending |
| Total | 5893 | 5045 canonical rows |

Catalog 2 release: 20251231.

Provider-reported Catalog 2 properties:

- 4539 bursts.
- 83 repeating sources.
- 1282 repeater-associated rows.

These are provider inventory counts, not an independently
completed scientific census.

Catalogue overlap prevents treating summed rows as unique
astronomical events.

The Repeaters Catalog contains source-level records.

Available normalized measurements include arrival times,
coordinates and uncertainties, dispersion measures,
fluence, flux density, width, scattering, frequency bounds,
peak frequency, repeater identifiers and quality flags.

## Breakthrough Listen optical products

Instrument archive: Automated Planet Finder (APF).

Eight FITS files, each containing a 2080 x 4608 image.

Total bytes: 153515520.

Validation:

- SHA-256 filename match: 8/8.
- FITS structural validation: 8/8.
- Scientific wavelength calibration: pending.
- Provider manifest reconciliation: pending.

### HIP 44072

| Observation date | Exposure seconds | Airmass |
|---|---:|---:|
| 2019-01-29 | 1800 | 1.1935 |
| 2019-01-29 | 684.01 | 1.2261 |
| 2019-03-19 | 1800 | 3.2872 |
| 2019-03-22 | 1800 | 1.0549 |
| 2019-03-22 | 924.1 | 1.0660 |
| 2019-03-25 | 1800 | 1.0727 |
| 2019-03-25 | 1800 | 1.0512 |

Total integration: 10608.11 seconds.

Seven exposures across four observing dates.

### HIP 84478

2019-03-15: 300 seconds, airmass 2.4768.

Combined optical integration: 10908.11 seconds.

These appear to be detector-image products rather than
fully extracted wavelength-calibrated spectra.

Header time-scale interpretation and calibration require
verification against instrument documentation.

## Breakthrough Listen radio products

Instrument archive: Green Bank Telescope (GBT).

Ten HDF5 FILTERBANK products, format version 1.0.

| Target | Files | Nominal total seconds |
|---|---:|---:|
| NGC 7027 directional diagnostics | 5 | 96.64 |
| B0329+54 | 2 | 239.80 |
| J0452-1759 | 1 | 299.93 |
| HIP 21421 | 1 | 299.93 |
| HIP 64084 | 1 | 3.05 |

NGC 7027 includes an on-target observation and four
directional offset pointings.

### Intermediate-resolution products

Five files:

- Frequency range: approximately 1023.929-1926.270 MHz.
- Channel spacing: 2861.023 Hz.
- Sample interval: 1.073742 seconds.
- Data type: float32.

### High-temporal-resolution products

Five files:

- Channel spacing: 366210.938 Hz.
- Sample interval: 0.000349525333 seconds.
- Data type: uint8.
- Main band: approximately 1818.237-2251.465 MHz.
- HIP 64084 extends to approximately 2720.801 MHz.

### Radio validation

- SHA-256 filename matches: 10/10.
- HDF5 container opening: 10/10.
- Representative numerical decoding: 10/10.
- Finite sampled measurements: 81920.
- Logical data-array volume: 2.775 GiB.
- Compression: HDF5 Bitshuffle filter 32008.

Outstanding scientific validation:

- Full-array readability.
- Axis-label inconsistencies.
- Mask shape and alignment.
- Zero-filled regions and valid channel coverage.
- Time reference interpretation.
- Instrumental units and calibration.
- Original provider manifest reconciliation.

No current GBT product targets HIP 44072.

No conventional few-hertz-resolution narrowband SETI
product has yet been identified in the local archive.

Sample intensity differences are not established
astrophysical detections.

## Preservation

Original products remain authoritative on the Pavilion.

Scientific analysis must use separately verified copies
and must not modify the original observational archive.
