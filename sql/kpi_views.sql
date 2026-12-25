-- =====================================================================
-- 9ARTAGI Football Intelligence - KPI view (run once in pgAdmin Query Tool,
-- on the artagi_dw database, after schema.sql)
--
-- Rules:
--  * rates are per 90 minutes, never raw totals (fair between players)
--  * NULL stays NULL: a missing statistic is never turned into zero
--  * enough_minutes = at least 450 minutes (5 full matches); dashboards ignore
--    the other rows for rate statistics (small-sample rule)
--  * goalkeeper-only measures (saves, goals conceded) are NULL for outfield players
--    already in the data, so they cannot pollute defender or midfielder KPIs
-- =====================================================================

CREATE OR REPLACE VIEW vw_player_season_kpi AS
SELECT
    f.stat_key,
    p.player_key,
    p.api_player_id,
    p.player_name,
    p.birth_date,
    s.season_year,
    s.season_label,
    c.club_name,
    comp.competition_name,
    comp.country            AS competition_country,
    comp.level_tier,
    pos.position_name,
    ac.category_name        AS age_category,
    f.age_at_season_start,
    -- raw measures needed by the dashboards
    f.minutes, f.appearances, f.lineups, f.rating,
    f.goals, f.assists, f.shots_total, f.shots_on, f.passes_key,
    f.tackles, f.interceptions, f.blocks,
    f.duels_total, f.duels_won, f.dribbles_attempts, f.dribbles_success,
    f.saves, f.goals_conceded,
    -- small-sample rule
    (COALESCE(f.minutes, 0) >= 450)                                      AS enough_minutes,
    -- KPIs per 90 minutes (NULL when minutes is 0/unknown or the measure is unknown)
    ROUND(f.goals          * 90.0 / NULLIF(f.minutes, 0), 2)             AS goals_p90,
    ROUND(f.assists        * 90.0 / NULLIF(f.minutes, 0), 2)             AS assists_p90,
    ROUND(f.shots_total    * 90.0 / NULLIF(f.minutes, 0), 2)             AS shots_p90,
    ROUND(f.passes_key     * 90.0 / NULLIF(f.minutes, 0), 2)             AS key_passes_p90,
    ROUND(f.tackles        * 90.0 / NULLIF(f.minutes, 0), 2)             AS tackles_p90,
    ROUND(f.interceptions  * 90.0 / NULLIF(f.minutes, 0), 2)             AS interceptions_p90,
    ROUND((f.tackles + f.interceptions) * 90.0 / NULLIF(f.minutes, 0), 2) AS defensive_actions_p90,
    ROUND(f.goals_conceded * 90.0 / NULLIF(f.minutes, 0), 2)             AS goals_conceded_p90,
    ROUND(f.saves          * 90.0 / NULLIF(f.minutes, 0), 2)             AS saves_p90,
    -- percentages
    ROUND(100.0 * f.duels_won        / NULLIF(f.duels_total, 0), 1)      AS duels_won_pct,
    ROUND(100.0 * f.dribbles_success / NULLIF(f.dribbles_attempts, 0), 1) AS dribble_success_pct,
    ROUND(100.0 * f.shots_on         / NULLIF(f.shots_total, 0), 1)      AS shots_on_target_pct,
    -- approximation: shots on target faced = saves + goals conceded
    ROUND(100.0 * f.saves / NULLIF(f.saves + f.goals_conceded, 0), 1)    AS save_pct_approx,
    p.photo_url,
    c.logo_url
FROM fact_player_season_stats f
JOIN dim_player        p    ON p.player_key          = f.player_key
JOIN dim_club          c    ON c.club_key            = f.club_key
JOIN dim_competition   comp ON comp.competition_key  = f.competition_key
JOIN dim_season        s    ON s.season_key          = f.season_key
JOIN dim_position      pos  ON pos.position_key      = f.position_key
JOIN dim_age_category  ac   ON ac.age_category_key   = f.age_category_key;

-- Quick check after creating it:
-- SELECT player_name, season_label, position_name, minutes, goals_p90, assists_p90
-- FROM vw_player_season_kpi WHERE enough_minutes ORDER BY goals_p90 DESC NULLS LAST LIMIT 10;


-- Field-level missingness by dataset and reason (for Matplotlib / Power BI).
CREATE OR REPLACE VIEW vw_data_quality_missingness AS
SELECT
    run_id,
    dataset,
    field_name,
    missing_reason,
    COUNT(*) AS missing_count,
    COUNT(DISTINCT record_key) AS affected_records
FROM etl_missing_value
GROUP BY run_id, dataset, field_name, missing_reason;

-- ETL execution summary with source-to-warehouse reconciliation metadata.
CREATE OR REPLACE VIEW vw_etl_run_summary AS
SELECT
    run_id,
    step,
    started_at,
    finished_at,
    rows_read,
    rows_loaded,
    rows_rejected,
    status,
    message,
    CASE
        WHEN rows_read IS NULL THEN NULL
        ELSE rows_read - COALESCE(rows_rejected, 0)
    END AS expected_accepted_rows
FROM etl_audit;
