# ORV-001 — Contemporary Radio Sky Survey

Accepted development checkpoint: December 23, 2026.

## Purpose

Independent contemporary radio research using public Long
Wavelength Array Orville observations and validated evidence
exchange with Rubin/Fink.

## Runtime

SableLinux Pavilion research workstation.

Development runtime:
~/radio-dev-orville

Isolated Python 3.13 virtual environment:
~/radio-dev-orville/.venv

Isolated GSL 2.8 native prefix:
~/radio-dev-orville/native

GSL source:
https://ftp.gnu.org/gnu/gsl/gsl-2.8.tar.gz

Official Orville reader:
https://github.com/lwa-project/orville_wideband_imager

Accepted upstream revision, source fingerprints and observed
installed package versions are preserved in this directory.

## Source components

- bin/orville-index.py: periodic archive availability indexing.
- bin/orville-correlate-v1.py: candidate-directed metadata search.
- bin/orville-ingest-pilot-v1.py: transactional ingestion pilot.
- systemd/: persistent hourly metadata collection units.

## Scientific limitations

Metadata coverage is nominal and geometry-screened.
Verified integration coverage and calibrated sensitivity require
independent scientific validation.

Native quality entries are preserved without claiming their
correspondence to decoded frequency channels.

Automatic bulk acquisition is not enabled.

Existing FRB database remains unchanged.

Original interactive acquisition and decoding prototypes must
be generalized into reusable versioned programs in future work.
