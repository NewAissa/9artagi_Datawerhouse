-- 9ARTAGI migration 001: field-level missingness and source lineage
-- Execute once on an existing artagi_dw database.
ALTER TABLE fact_player_season_stats
    ADD COLUMN IF NOT EXISTS source_file TEXT,
    ADD COLUMN IF NOT EXISTS etl_run_id INTEGER;

ALTER TABLE fact_team_standings
    ADD COLUMN IF NOT EXISTS source_file TEXT,
    ADD COLUMN IF NOT EXISTS etl_run_id INTEGER;

CREATE TABLE IF NOT EXISTS etl_missing_value (
    missing_id BIGSERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES etl_audit(run_id),
    dataset TEXT NOT NULL,
    record_key TEXT,
    source_file TEXT,
    field_name TEXT NOT NULL,
    missing_reason TEXT NOT NULL CHECK (
        missing_reason IN (
            'SOURCE_NOT_REPORTED',
            'NOT_APPLICABLE',
            'SOURCE_ERROR',
            'NOT_LOADED',
            'UNKNOWN_MISSING'
        )
    ),
    detected_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_missing_run ON etl_missing_value(run_id);
CREATE INDEX IF NOT EXISTS ix_missing_field ON etl_missing_value(field_name, missing_reason);
