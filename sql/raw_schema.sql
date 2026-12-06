-- Raw layer: an exact text copy of each published file, plus where it came from.
-- {schema} is filled in by ingestion/load.py ("raw" normally, a throwaway
-- schema in the integration test).

CREATE SCHEMA IF NOT EXISTS {schema};

-- One row per downloaded file that is currently loaded, per dataset and month.
-- A revised file for the same month replaces the earlier entry.
CREATE TABLE IF NOT EXISTS {schema}.file_log (
    dataset          text        NOT NULL,
    source_period    text        NOT NULL,   -- YYYY-MM, from the manifest
    source_url       text        NOT NULL,
    local_file       text        NOT NULL,
    file_sha256      text        NOT NULL,
    download_method  text        NOT NULL,   -- download | manual
    downloaded_at    timestamptz,            -- NULL for manually supplied files
    row_count        integer     NOT NULL,
    loaded_at        timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (dataset, source_period)
);

-- A&E monthly provider file. Every source column is text, exactly as published,
-- including the TOTAL row (kept for reconciliation later).
CREATE TABLE IF NOT EXISTS {schema}.ae_monthly (
    period               text,
    org_code             text,
    parent_org           text,
    org_name             text,
    att_type1            text,
    att_type2            text,
    att_other            text,
    att_booked_type1     text,
    att_booked_type2     text,
    att_booked_other     text,
    over4h_type1         text,
    over4h_type2         text,
    over4h_other         text,
    over4h_booked_type1  text,
    over4h_booked_type2  text,
    over4h_booked_other  text,
    dta_wait_4_12h       text,
    dta_wait_12h_plus    text,
    emerg_adm_ae_type1   text,
    emerg_adm_ae_type2   text,
    emerg_adm_ae_other   text,
    emerg_adm_other      text,
    -- lineage columns, added by the loader
    source_period        text        NOT NULL,
    source_file          text        NOT NULL,
    file_sha256          text        NOT NULL,
    source_line          integer     NOT NULL,
    loaded_at            timestamptz NOT NULL DEFAULT now()
);
