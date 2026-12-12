# Independent Z890 computational astronomy

Checkpoint: 2026-12-12

## Verified readiness

- SableLinux operational.
- Intel Core Ultra 5 245K, 14 cores.
- Approximately 30 GiB usable RAM.
- Approximately 27 GiB available at audit time.
- No configured swap at audit time.
- Python 3.13.7.
- Dedicated encrypted research volume mounted.
- Approximately 894 GiB available on research volume.
- Research volume writable by project administrator.
- SSH and rsync available.
- Noninteractive Pavilion SSH access verified.
- GitHub SSH authentication verified.
- Local repository synchronized at baseline checkpoint.
- GPU device nodes present; computation not validated.

## Architectural boundaries

The Pavilion remains authoritative for acquisition,
indexing, monitoring and original observational products.

Z890 performs independent computational analysis.

No live SQLite database sharing over network filesystems.
No mandatory Pavilion dependency on Z890 availability.
No interference with Rubin/Fink production environments.

## Proposed storage organization

Respect the existing research volume organization.

Repository and analysis software remain separate from
large observational and derived datasets.

Proposed dedicated Radio Astronomy subdirectories within
existing data and engineering hierarchies require review.

## Scientific environment

Create an independent versioned Python virtual environment.

Initial dependencies:

- numpy
- scipy
- astropy
- h5py
- hdf5plugin
- matplotlib
- pandas

Later evaluation:

- blimpy
- turboSETI
- astroquery
- numba
- specialist pulsar processing software

Record exact package versions and runtime compatibility.

Avoid system-wide Python modifications.

## Scientific exports

Transfer immutable observational products with original
manifests and independently verified SHA-256 digests.

SQLite exports must be transactionally consistent.

Record source checkpoint, schema version, record counts,
creation time and file fingerprints.

Do not treat an analysis copy as a complete independent
backup until backup and restoration criteria are met.

## Initial experiment

PULSAR-001: independent recovery of B0329+54.

CPU-first implementation with bounded memory usage.
GPU acceleration is deferred until scientific correctness
has been demonstrated.

No analysis environment, transfer procedure or experiment
has yet been implemented or accepted by this checkpoint.
