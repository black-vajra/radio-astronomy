PRAGMA foreign_keys = ON;

BEGIN IMMEDIATE;

CREATE TABLE sources (
    source_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    homepage TEXT NOT NULL,
    documentation_url TEXT,
    access_status TEXT NOT NULL,
    license_status TEXT NOT NULL,
    rate_limit_status TEXT NOT NULL
) STRICT;

CREATE TABLE catalog_releases (
    source_id TEXT NOT NULL,
    catalog_id TEXT NOT NULL,
    version TEXT NOT NULL,
    published_at TEXT,
    expected_rows INTEGER,
    metadata_json TEXT NOT NULL
        CHECK(json_valid(metadata_json)),
    PRIMARY KEY(source_id, catalog_id, version),
    FOREIGN KEY(source_id)
        REFERENCES sources(source_id)
) STRICT;

CREATE TABLE fetch_runs (
    run_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    request_url TEXT NOT NULL,
    started_utc TEXT NOT NULL,
    completed_utc TEXT,
    status TEXT NOT NULL
        CHECK(status IN (
            'running', 'success', 'failed', 'interrupted'
        )),
    http_status INTEGER,
    error_message TEXT,
    adapter_version TEXT NOT NULL,
    FOREIGN KEY(source_id)
        REFERENCES sources(source_id)
) STRICT;

CREATE TABLE raw_payloads (
    sha256 TEXT PRIMARY KEY
        CHECK(length(sha256) = 64),
    relative_path TEXT NOT NULL UNIQUE,
    size_bytes INTEGER NOT NULL
        CHECK(size_bytes >= 0),
    first_retrieved_utc TEXT NOT NULL
) STRICT;

CREATE TABLE fetch_payloads (
    run_id TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    retrieved_utc TEXT NOT NULL,
    final_url TEXT NOT NULL,
    content_type TEXT,
    headers_json TEXT
        CHECK(headers_json IS NULL OR json_valid(headers_json)),
    PRIMARY KEY(run_id, sha256),
    FOREIGN KEY(run_id)
        REFERENCES fetch_runs(run_id),
    FOREIGN KEY(sha256)
        REFERENCES raw_payloads(sha256)
) STRICT;

CREATE TABLE source_records (
    record_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    catalog_id TEXT NOT NULL,
    native_event_id TEXT NOT NULL,
    native_sub_num INTEGER NOT NULL
        CHECK(native_sub_num >= 0),
    first_seen_utc TEXT NOT NULL,
    UNIQUE(
        source_id,
        catalog_id,
        native_event_id,
        native_sub_num
    ),
    FOREIGN KEY(source_id)
        REFERENCES sources(source_id)
) STRICT;

CREATE TABLE observations (
    observation_id INTEGER PRIMARY KEY,
    record_id INTEGER NOT NULL,
    catalog_version TEXT NOT NULL,
    row_sha256 TEXT NOT NULL
        CHECK(length(row_sha256) = 64),

    tns_name TEXT,
    repeater_name TEXT,

    mjd_400 REAL,
    mjd_400_err REAL,
    mjd_inf REAL,
    mjd_inf_err REAL,
    time_scale TEXT,

    ra_deg REAL,
    ra_err_deg REAL,
    dec_deg REAL,
    dec_err_deg REAL,
    coordinate_reference TEXT,

    dm_fitb REAL,
    dm_fitb_err REAL,
    bonsai_dm REAL,
    dm_exc_ne2001 REAL,
    dm_exc_ymw16 REAL,

    snr_fitb REAL,
    bonsai_snr REAL,

    fluence_jy_ms REAL,
    fluence_err_jy_ms REAL,
    flux_jy REAL,
    flux_err_jy REAL,

    width_seconds REAL,
    width_err_seconds REAL,
    scattering_seconds REAL,
    scattering_err_seconds REAL,

    low_freq_mhz REAL,
    high_freq_mhz REAL,
    peak_freq_mhz REAL,

    excluded_flag INTEGER,
    sidelobe_flag INTEGER,
    catalog1_flag INTEGER,
    flag_frac REAL,

    native_json TEXT NOT NULL
        CHECK(json_valid(native_json)),
    first_retrieved_utc TEXT NOT NULL,

    UNIQUE(record_id, catalog_version, row_sha256),

    FOREIGN KEY(record_id)
        REFERENCES source_records(record_id)
) STRICT;

CREATE TABLE observation_links (
    observation_id INTEGER NOT NULL,
    run_id TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    row_index INTEGER NOT NULL
        CHECK(row_index >= 0),
    PRIMARY KEY(
        observation_id, run_id, sha256, row_index
    ),
    FOREIGN KEY(observation_id)
        REFERENCES observations(observation_id),
    FOREIGN KEY(run_id, sha256)
        REFERENCES fetch_payloads(run_id, sha256)
) STRICT;

CREATE TABLE checkpoints (
    source_id TEXT NOT NULL,
    catalog_id TEXT NOT NULL,
    catalog_version TEXT NOT NULL,
    stream_id TEXT NOT NULL,
    next_page INTEGER NOT NULL
        CHECK(next_page >= 1),
    page_size INTEGER NOT NULL
        CHECK(page_size >= 1),
    updated_utc TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0
        CHECK(completed IN (0, 1)),
    PRIMARY KEY(
        source_id, catalog_id,
        catalog_version, stream_id
    ),
    FOREIGN KEY(source_id, catalog_id, catalog_version)
        REFERENCES catalog_releases(
            source_id, catalog_id, version
        )
) STRICT;

CREATE INDEX idx_observations_tns
    ON observations(tns_name);

CREATE INDEX idx_observations_repeater
    ON observations(repeater_name);

CREATE INDEX idx_observations_mjd
    ON observations(mjd_400);

CREATE INDEX idx_observations_dm
    ON observations(dm_fitb);

CREATE INDEX idx_observations_coordinates
    ON observations(ra_deg, dec_deg);

CREATE INDEX idx_fetch_runs_status
    ON fetch_runs(source_id, status);

PRAGMA user_version = 1;

COMMIT;
