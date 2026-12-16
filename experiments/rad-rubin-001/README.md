# RAD-RUBIN-001 experimental coordination pilot

Live manual acceptance: 2026-12-16. See [scientific and engineering journal](../../docs/checkpoints/2026-12-16-rad-rubin-001.md).

This directory preserves the exact operator-tested runner and the original synthetic fixture. It is not a production deployment. The runner is deliberately tied to generation 20261216T141614703029Z and three existing optical referrals; it cannot yet select today's targets automatically. Local optical identity and quality gates, archival radio continuum analysis and metadata queries are limited to the implemented pilot. The local Breakthrough Listen inventory is a header screen only; the remote archive and spectra remain unexamined. Provider coverage and sensitivity remain distinct from catalogue matches.

## Run on the Z890 Rubin host

Requirements: working operator-configured SSH alias to Pavilion (`sable-hp-lan`); a Rubin Python environment containing numpy and astropy; a stable Pavilion Python environment containing h5py and numpy; read access to both existing databases and provider holdings. The runner opens canonical SQLite databases read-only and writes separate evidence directories. No services or timer installed.

Verify runner SHA-256:

```bash
sha256sum rad_rubin.py
# Expected:
# be631bf61a91ba5a201d2628657e27a2ec6a15d28cdc4d6f7551319077c3a660
```

From this directory on the Z890, after choosing an actual compatible stable Pavilion Python interpreter:

```bash
export RAD_PYTHON=/absolute/path/to/validated/pavilion/python
"$HOME/rubin-live/venv/bin/python" -u rad_rubin.py
```

The runner reports COMPLETE, PARTIAL or STOPPED; output defaults to ~/RAD-RUBIN-001/REPORT.md. Same output retains the original optical snapshot and successful provider responses. A new --out directory performs a fresh snapshot of the same original referral queue, not a new daily selection. Preserve original reports before rerunning. Cache corruption requires a separate output directory. Review coverage and controls before interpreting any signal or negative result. Do not rely on the temporary restoration-test environment for future recurrent use.

Synthetic fixture: `python3 test.py` with numpy, astropy and h5py on a development machine; fixture uses temporary synthetic data and mocked provider responses, not live observations. Prior development tests passed and the operator reported the live run's six gates PASS. This publication rechecked Python compilation; no new live run was initiated.

## Next engineering gate

Replace the hard-coded referral queue with a validated, versioned manifest and freeze inputs per run. Use immutable generation directories, tested stable dependencies, reproducible provenance, appropriate provider quotas and explicit data/coverage statuses. Ensure any reranking uses verified evidence. Develop targeted public Listen coverage lookup and science-product validation. Keep Pavilion acquisition independent and Z890 analysis separate until a unified architecture and merger have been separately reviewed. Daily operation is a manual scientific review objective, not permission for unattended polling or data downloads.
