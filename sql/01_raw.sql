-- RAW layer: every row from the zip files, unchanged.
CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.complaints CASCADE;

CREATE TABLE raw.complaints (
    source_file        TEXT   NOT NULL,
    date_received      DATE   NOT NULL,
    product            TEXT   NOT NULL,
    sub_product        TEXT,
    issue              TEXT   NOT NULL,
    sub_issue          TEXT,
    narrative          TEXT,
    public_response    TEXT,
    company            TEXT   NOT NULL,
    state              TEXT,
    zip_code           TEXT,               -- text: some are masked, like 800XX
    tags               TEXT,
    submitted_via      TEXT,
    date_sent          DATE,
    company_response   TEXT,
    timely_response    TEXT,
    complaint_id       BIGINT NOT NULL
);
