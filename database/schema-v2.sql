-- RadioAstronomyDataAnalysis
-- Proposed additive schema migration: v1 -> v2
-- CHIME/FRB Outrigger localization and host associations.

CREATE TABLE radio_localizations (
    localization_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    catalog_id TEXT NOT NULL,
    catalog_version TEXT NOT NULL,
    native_event_id TEXT NOT NULL,
    tns_name TEXT,
    repeater_name TEXT,

    ra_deg REAL NOT NULL
        CHECK (ra_deg >= 0 AND ra_deg < 360),

    dec_deg REAL NOT NULL
        CHECK (dec_deg >= -90 AND dec_deg <= 90),

    coordinate_reference TEXT NOT NULL,

    major_sigma_arcmin REAL NOT NULL
        CHECK (major_sigma_arcmin > 0),

    minor_sigma_arcmin REAL NOT NULL
        CHECK (minor_sigma_arcmin > 0),

    position_angle_deg REAL NOT NULL,

    dm REAL,
    dm_ne2001 REAL,
    dm_halo_yt20 REAL,

    flux_jy REAL,
    flux_err_jy REAL,
    fluence_jy_ms REAL,
    fluence_err_jy_ms REAL,

    host_class TEXT,
    host_notes TEXT,

    native_json TEXT NOT NULL,
    row_sha256 TEXT NOT NULL
        CHECK (length(row_sha256) = 64),

    first_retrieved_utc TEXT NOT NULL,

    CHECK (major_sigma_arcmin >= minor_sigma_arcmin),

    UNIQUE (
        source_id,
        catalog_id,
        catalog_version,
        native_event_id,
        row_sha256
    ),

    FOREIGN KEY (
        source_id, catalog_id, catalog_version
    ) REFERENCES catalog_releases (
        source_id, catalog_id, version
    )
) STRICT;

CREATE TABLE localization_links (
    localization_id INTEGER NOT NULL,
    run_id TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    row_index INTEGER NOT NULL CHECK (row_index >= 0),

    PRIMARY KEY (
        localization_id, run_id, sha256, row_index
    ),

    FOREIGN KEY (localization_id)
        REFERENCES radio_localizations(localization_id),

    FOREIGN KEY (run_id, sha256)
        REFERENCES fetch_payloads(run_id, sha256)
) STRICT;

CREATE TABLE optical_host_candidates (
    candidate_id INTEGER PRIMARY KEY,
    localization_id INTEGER NOT NULL,

    candidate_rank INTEGER NOT NULL
        CHECK (candidate_rank IN (1, 2)),

    native_host_id TEXT,

    ra_deg REAL
        CHECK (ra_deg >= 0 AND ra_deg < 360),

    dec_deg REAL
        CHECK (dec_deg >= -90 AND dec_deg <= 90),

    association_probability REAL
        CHECK (
            association_probability >= 0
            AND association_probability <= 1
        ),

    r_magnitude REAL,

    spectroscopic_redshift REAL,
    spectroscopic_redshift_source TEXT,

    photometric_redshift REAL,
    photometric_redshift_l95 REAL,
    photometric_redshift_u95 REAL,

    UNIQUE (localization_id, candidate_rank),

    FOREIGN KEY (localization_id)
        REFERENCES radio_localizations(localization_id)
) STRICT;

CREATE TABLE persistent_radio_measurements (
    measurement_id INTEGER PRIMARY KEY,
    localization_id INTEGER NOT NULL,

    luminosity_erg_s_hz REAL NOT NULL
        CHECK (luminosity_erg_s_hz >= 0),

    measurement_kind TEXT NOT NULL
        CHECK (
            measurement_kind IN (
                'detection', 'upper_limit'
            )
        ),

    frequency_mhz REAL
        CHECK (frequency_mhz > 0),

    native_value TEXT NOT NULL,
    provider_notes TEXT,

    UNIQUE (localization_id),

    FOREIGN KEY (localization_id)
        REFERENCES radio_localizations(localization_id)
) STRICT;

CREATE TABLE cross_catalog_links (
    localization_id INTEGER NOT NULL,
    record_id INTEGER NOT NULL,

    match_method TEXT NOT NULL,
    verification_status TEXT NOT NULL,

    PRIMARY KEY (localization_id, record_id),

    FOREIGN KEY (localization_id)
        REFERENCES radio_localizations(localization_id),

    FOREIGN KEY (record_id)
        REFERENCES source_records(record_id)
) STRICT;

CREATE INDEX idx_localization_coordinates
    ON radio_localizations(ra_deg, dec_deg);

CREATE INDEX idx_localization_event
    ON radio_localizations(source_id, native_event_id);

CREATE INDEX idx_optical_host_coordinates
    ON optical_host_candidates(ra_deg, dec_deg);

PRAGMA user_version = 2;
