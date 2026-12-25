--
-- PostgreSQL database dump
--

\restrict opGfx69XjXEni9XlubD5tnZuwDcrITHNQbxAWzfYJPP0B6hNNRFi2UYzXyCVHfF

-- Dumped from database version 18.4
-- Dumped by pg_dump version 18.4

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: public; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA public;


--
-- Name: SCHEMA public; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA public IS 'standard public schema';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cfg_params; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cfg_params (
    name text NOT NULL,
    value numeric NOT NULL,
    note text
);


--
-- Name: cfg_score_weights; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cfg_score_weights (
    position_name text NOT NULL,
    kpi text NOT NULL,
    kpi_label text NOT NULL,
    higher_is_better boolean NOT NULL,
    weight numeric DEFAULT 1 NOT NULL
);


--
-- Name: dim_age_category; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_age_category (
    age_category_key integer NOT NULL,
    category_name text NOT NULL,
    min_age smallint,
    max_age smallint
);


--
-- Name: dim_age_category_age_category_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_age_category_age_category_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_age_category_age_category_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_age_category_age_category_key_seq OWNED BY public.dim_age_category.age_category_key;


--
-- Name: dim_club; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_club (
    club_key integer NOT NULL,
    api_team_id integer NOT NULL,
    club_name text NOT NULL
);


--
-- Name: dim_club_club_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_club_club_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_club_club_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_club_club_key_seq OWNED BY public.dim_club.club_key;


--
-- Name: dim_competition; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_competition (
    competition_key integer NOT NULL,
    api_league_id integer NOT NULL,
    competition_name text NOT NULL,
    country text,
    level_tier smallint
);


--
-- Name: dim_competition_competition_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_competition_competition_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_competition_competition_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_competition_competition_key_seq OWNED BY public.dim_competition.competition_key;


--
-- Name: dim_player; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_player (
    player_key integer NOT NULL,
    api_player_id integer NOT NULL,
    player_name text NOT NULL,
    firstname text,
    lastname text,
    birth_date date,
    nationality text,
    height_cm smallint,
    weight_kg smallint,
    eligibility_status text DEFAULT 'to_verify'::text NOT NULL,
    manual_check_done boolean DEFAULT false NOT NULL
);


--
-- Name: dim_player_player_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_player_player_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_player_player_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_player_player_key_seq OWNED BY public.dim_player.player_key;


--
-- Name: dim_position; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_position (
    position_key integer NOT NULL,
    position_name text NOT NULL
);


--
-- Name: dim_position_position_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_position_position_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_position_position_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_position_position_key_seq OWNED BY public.dim_position.position_key;


--
-- Name: dim_season; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_season (
    season_key integer NOT NULL,
    season_year smallint NOT NULL,
    season_label text NOT NULL
);


--
-- Name: dim_season_season_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_season_season_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_season_season_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_season_season_key_seq OWNED BY public.dim_season.season_key;


--
-- Name: dim_source; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dim_source (
    source_key integer NOT NULL,
    source_name text NOT NULL,
    source_type text NOT NULL
);


--
-- Name: dim_source_source_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dim_source_source_key_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dim_source_source_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dim_source_source_key_seq OWNED BY public.dim_source.source_key;


--
-- Name: etl_audit; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.etl_audit (
    run_id integer NOT NULL,
    step text NOT NULL,
    started_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    rows_read integer,
    rows_loaded integer,
    rows_rejected integer,
    status text,
    message text
);


--
-- Name: etl_audit_run_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.etl_audit_run_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: etl_audit_run_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.etl_audit_run_id_seq OWNED BY public.etl_audit.run_id;


--
-- Name: etl_missing_value; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.etl_missing_value (
    missing_id bigint NOT NULL,
    run_id integer NOT NULL,
    dataset text NOT NULL,
    record_key text,
    source_file text,
    field_name text NOT NULL,
    missing_reason text NOT NULL,
    detected_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT etl_missing_value_missing_reason_check CHECK ((missing_reason = ANY (ARRAY['SOURCE_NOT_REPORTED'::text, 'NOT_APPLICABLE'::text, 'SOURCE_ERROR'::text, 'NOT_LOADED'::text, 'UNKNOWN_MISSING'::text])))
);


--
-- Name: etl_missing_value_missing_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.etl_missing_value_missing_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: etl_missing_value_missing_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.etl_missing_value_missing_id_seq OWNED BY public.etl_missing_value.missing_id;


--
-- Name: etl_rejected; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.etl_rejected (
    reject_id integer NOT NULL,
    run_id integer,
    source_file text,
    reason text NOT NULL,
    record jsonb
);


--
-- Name: etl_rejected_reject_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.etl_rejected_reject_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: etl_rejected_reject_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.etl_rejected_reject_id_seq OWNED BY public.etl_rejected.reject_id;


--
-- Name: fact_player_season_stats; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.fact_player_season_stats (
    stat_key bigint NOT NULL,
    player_key integer NOT NULL,
    club_key integer NOT NULL,
    competition_key integer NOT NULL,
    season_key integer NOT NULL,
    position_key integer NOT NULL,
    age_category_key integer NOT NULL,
    source_key integer NOT NULL,
    age_at_season_start smallint,
    appearances integer,
    lineups integer,
    minutes integer,
    rating numeric(4,2),
    subs_in integer,
    subs_out integer,
    bench integer,
    shots_total integer,
    shots_on integer,
    goals integer,
    assists integer,
    goals_conceded integer,
    saves integer,
    passes_total integer,
    passes_key integer,
    passes_accuracy numeric(6,2),
    tackles integer,
    blocks integer,
    interceptions integer,
    duels_total integer,
    duels_won integer,
    dribbles_attempts integer,
    dribbles_success integer,
    fouls_drawn integer,
    fouls_committed integer,
    yellow integer,
    yellow_red integer,
    red integer,
    pen_scored integer,
    pen_missed integer,
    pen_saved integer,
    quality_flag text,
    extracted_at timestamp with time zone,
    source_file text,
    etl_run_id integer
);


--
-- Name: fact_player_season_stats_stat_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.fact_player_season_stats_stat_key_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: fact_player_season_stats_stat_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.fact_player_season_stats_stat_key_seq OWNED BY public.fact_player_season_stats.stat_key;


--
-- Name: fact_team_standings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.fact_team_standings (
    standing_key bigint NOT NULL,
    club_key integer NOT NULL,
    competition_key integer NOT NULL,
    season_key integer NOT NULL,
    source_key integer NOT NULL,
    rank_position smallint,
    points smallint,
    played smallint,
    wins smallint,
    draws smallint,
    losses smallint,
    goals_for smallint,
    goals_against smallint,
    extracted_at timestamp with time zone,
    source_file text,
    etl_run_id integer
);


--
-- Name: fact_team_standings_standing_key_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.fact_team_standings_standing_key_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: fact_team_standings_standing_key_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.fact_team_standings_standing_key_seq OWNED BY public.fact_team_standings.standing_key;


--
-- Name: vw_data_quality_missingness; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_data_quality_missingness AS
 SELECT run_id,
    dataset,
    field_name,
    missing_reason,
    count(*) AS missing_count,
    count(DISTINCT record_key) AS affected_records
   FROM public.etl_missing_value
  GROUP BY run_id, dataset, field_name, missing_reason;


--
-- Name: vw_player_season_kpi; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_player_season_kpi AS
 SELECT f.stat_key,
    p.player_key,
    p.api_player_id,
    p.player_name,
    p.birth_date,
    s.season_year,
    s.season_label,
    c.club_name,
    comp.competition_name,
    comp.country AS competition_country,
    comp.level_tier,
    pos.position_name,
    ac.category_name AS age_category,
    f.age_at_season_start,
    f.minutes,
    f.appearances,
    f.lineups,
    f.rating,
    f.goals,
    f.assists,
    f.shots_total,
    f.shots_on,
    f.passes_key,
    f.tackles,
    f.interceptions,
    f.blocks,
    f.duels_total,
    f.duels_won,
    f.dribbles_attempts,
    f.dribbles_success,
    f.saves,
    f.goals_conceded,
    (COALESCE(f.minutes, 0) >= 450) AS enough_minutes,
    round((((f.goals)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS goals_p90,
    round((((f.assists)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS assists_p90,
    round((((f.shots_total)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS shots_p90,
    round((((f.passes_key)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS key_passes_p90,
    round((((f.tackles)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS tackles_p90,
    round((((f.interceptions)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS interceptions_p90,
    round(((((f.tackles + f.interceptions))::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS defensive_actions_p90,
    round((((f.goals_conceded)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS goals_conceded_p90,
    round((((f.saves)::numeric * 90.0) / (NULLIF(f.minutes, 0))::numeric), 2) AS saves_p90,
    round(((100.0 * (f.duels_won)::numeric) / (NULLIF(f.duels_total, 0))::numeric), 1) AS duels_won_pct,
    round(((100.0 * (f.dribbles_success)::numeric) / (NULLIF(f.dribbles_attempts, 0))::numeric), 1) AS dribble_success_pct,
    round(((100.0 * (f.shots_on)::numeric) / (NULLIF(f.shots_total, 0))::numeric), 1) AS shots_on_target_pct,
    round(((100.0 * (f.saves)::numeric) / (NULLIF((f.saves + f.goals_conceded), 0))::numeric), 1) AS save_pct_approx
   FROM ((((((public.fact_player_season_stats f
     JOIN public.dim_player p ON ((p.player_key = f.player_key)))
     JOIN public.dim_club c ON ((c.club_key = f.club_key)))
     JOIN public.dim_competition comp ON ((comp.competition_key = f.competition_key)))
     JOIN public.dim_season s ON ((s.season_key = f.season_key)))
     JOIN public.dim_position pos ON ((pos.position_key = f.position_key)))
     JOIN public.dim_age_category ac ON ((ac.age_category_key = f.age_category_key)));


--
-- Name: vw_player_agg; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_player_agg AS
 WITH base AS (
         SELECT k.stat_key,
            k.player_key,
            k.api_player_id,
            k.player_name,
            k.birth_date,
            k.season_year,
            k.season_label,
            k.club_name,
            k.competition_name,
            k.competition_country,
            k.level_tier,
            k.position_name,
            k.age_category,
            k.age_at_season_start,
            k.minutes,
            k.appearances,
            k.lineups,
            k.rating,
            k.goals,
            k.assists,
            k.shots_total,
            k.shots_on,
            k.passes_key,
            k.tackles,
            k.interceptions,
            k.blocks,
            k.duels_total,
            k.duels_won,
            k.dribbles_attempts,
            k.dribbles_success,
            k.saves,
            k.goals_conceded,
            k.enough_minutes,
            k.goals_p90,
            k.assists_p90,
            k.shots_p90,
            k.key_passes_p90,
            k.tackles_p90,
            k.interceptions_p90,
            k.defensive_actions_p90,
            k.goals_conceded_p90,
            k.saves_p90,
            k.duels_won_pct,
            k.dribble_success_pct,
            k.shots_on_target_pct,
            k.save_pct_approx,
                CASE
                    WHEN (k.position_name = 'Forward'::text) THEN 'Attacker'::text
                    ELSE k.position_name
                END AS pos
           FROM public.vw_player_season_kpi k
        ), sums AS (
         SELECT base.api_player_id,
            max(base.player_name) AS player_name,
            min(base.season_year) AS first_season,
            max(base.season_year) AS last_season,
            count(DISTINCT base.season_year) AS seasons,
            sum(base.minutes) AS minutes,
            sum(base.goals) AS goals,
            sum(base.assists) AS assists,
            sum(base.shots_total) AS shots_total,
            sum(base.passes_key) AS passes_key,
            sum(base.tackles) AS tackles,
            sum(base.interceptions) AS interceptions,
            sum(base.duels_total) AS duels_total,
            sum(base.duels_won) AS duels_won,
            sum(base.dribbles_attempts) AS dribbles_attempts,
            sum(base.dribbles_success) AS dribbles_success,
            sum(base.saves) AS saves,
            sum(base.goals_conceded) AS goals_conceded,
            (sum((base.rating * (base.minutes)::numeric)) FILTER (WHERE ((base.rating IS NOT NULL) AND (base.minutes > 0))) / (NULLIF(sum(base.minutes) FILTER (WHERE ((base.rating IS NOT NULL) AND (base.minutes > 0))), 0))::numeric) AS rating
           FROM base
          GROUP BY base.api_player_id
        ), main_pos AS (
         SELECT DISTINCT ON (base.api_player_id) base.api_player_id,
            base.pos AS "position"
           FROM base
          ORDER BY base.api_player_id, COALESCE(base.minutes, 0) DESC, base.season_year DESC
        ), latest AS (
         SELECT DISTINCT ON (base.api_player_id) base.api_player_id,
            base.club_name AS club,
            base.age_at_season_start AS age,
            base.age_category,
            base.birth_date
           FROM base
          ORDER BY base.api_player_id, base.season_year DESC, COALESCE(base.minutes, 0) DESC
        ), calc AS (
         SELECT s.api_player_id,
            s.player_name,
            s.first_season,
            s.last_season,
            s.seasons,
            s.minutes,
            s.goals,
            s.assists,
            s.shots_total,
            s.passes_key,
            s.tackles,
            s.interceptions,
            s.duels_total,
            s.duels_won,
            s.dribbles_attempts,
            s.dribbles_success,
            s.saves,
            s.goals_conceded,
            s.rating,
            mp."position",
            l.club,
            l.age,
            l.age_category,
            l.birth_date,
            (((s.goals)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS goals_p90,
            (((s.assists)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS assists_p90,
            (((s.shots_total)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS shots_p90,
            (((s.passes_key)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS key_passes_p90,
            (((s.tackles)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS tackles_p90,
            (((s.interceptions)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS interceptions_p90,
                CASE
                    WHEN ((s.tackles IS NULL) OR (s.interceptions IS NULL)) THEN NULL::numeric
                    ELSE ((((s.tackles + s.interceptions))::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric)
                END AS defensive_actions_p90,
            (((s.saves)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric) AS saves_p90,
                CASE
                    WHEN ((s.goals_conceded = 0) AND (s.saves > 0) AND (s.minutes >= 900)) THEN NULL::numeric
                    ELSE (((s.goals_conceded)::numeric * 90.0) / (NULLIF(s.minutes, 0))::numeric)
                END AS conceded_p90,
                CASE
                    WHEN (s.duels_won > s.duels_total) THEN NULL::numeric
                    ELSE ((100.0 * (s.duels_won)::numeric) / (NULLIF(s.duels_total, 0))::numeric)
                END AS duels_won_pct,
                CASE
                    WHEN (s.dribbles_success > s.dribbles_attempts) THEN NULL::numeric
                    ELSE ((100.0 * (s.dribbles_success)::numeric) / (NULLIF(s.dribbles_attempts, 0))::numeric)
                END AS dribble_success_pct,
                CASE
                    WHEN ((s.goals_conceded = 0) AND (s.saves > 0) AND (s.minutes >= 900)) THEN NULL::numeric
                    ELSE ((100.0 * (s.saves)::numeric) / (NULLIF((s.saves + s.goals_conceded), 0))::numeric)
                END AS save_pct,
            ((s.goals_conceded = 0) AND (s.saves > 0) AND (s.minutes >= 900)) AS gk_suspect
           FROM ((sums s
             JOIN main_pos mp USING (api_player_id))
             JOIN latest l USING (api_player_id))
        )
 SELECT c.api_player_id,
    c.player_name,
    c.first_season,
    c.last_season,
    c.seasons,
    c.minutes,
    c.goals,
    c.assists,
    c.shots_total,
    c.passes_key,
    c.tackles,
    c.interceptions,
    c.duels_total,
    c.duels_won,
    c.dribbles_attempts,
    c.dribbles_success,
    c.saves,
    c.goals_conceded,
    c.rating,
    c."position",
    c.club,
    c.age,
    c.age_category,
    c.birth_date,
    c.goals_p90,
    c.assists_p90,
    c.shots_p90,
    c.key_passes_p90,
    c.tackles_p90,
    c.interceptions_p90,
    c.defensive_actions_p90,
    c.saves_p90,
    c.conceded_p90,
    c.duels_won_pct,
    c.dribble_success_pct,
    c.save_pct,
    c.gk_suspect,
        CASE
            WHEN (c.age IS NULL) THEN 'Unknown'::text
            WHEN (c.age <= 19) THEN 'U20'::text
            WHEN (c.age <= 22) THEN '20-22'::text
            WHEN (c.age <= 25) THEN '23-25'::text
            WHEN (c.age <= 28) THEN '26-28'::text
            ELSE '29+'::text
        END AS age_band,
    dp.eligibility_status
   FROM (calc c
     LEFT JOIN public.dim_player dp ON ((dp.api_player_id = c.api_player_id)));


--
-- Name: vw_player_season_context; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_player_season_context AS
 SELECT k.stat_key,
    k.player_key,
    k.api_player_id,
    k.player_name,
    k.birth_date,
    k.season_year,
    k.season_label,
    k.club_name,
    k.competition_name,
    k.competition_country,
    k.level_tier,
    k.position_name,
    k.age_category,
    k.age_at_season_start,
    k.minutes,
    k.appearances,
    k.lineups,
    k.rating,
    k.goals,
    k.assists,
    k.shots_total,
    k.shots_on,
    k.passes_key,
    k.tackles,
    k.interceptions,
    k.blocks,
    k.duels_total,
    k.duels_won,
    k.dribbles_attempts,
    k.dribbles_success,
    k.saves,
    k.goals_conceded,
    k.enough_minutes,
    k.goals_p90,
    k.assists_p90,
    k.shots_p90,
    k.key_passes_p90,
    k.tackles_p90,
    k.interceptions_p90,
    k.defensive_actions_p90,
    k.goals_conceded_p90,
    k.saves_p90,
    k.duels_won_pct,
    k.dribble_success_pct,
    k.shots_on_target_pct,
    k.save_pct_approx,
    st.rank_position AS club_rank,
    st.points AS club_points,
    st.played AS club_played
   FROM (public.vw_player_season_kpi k
     LEFT JOIN ( SELECT c.club_name,
            comp.competition_name,
            s.season_year,
            f.rank_position,
            f.points,
            f.played
           FROM (((public.fact_team_standings f
             JOIN public.dim_club c ON ((c.club_key = f.club_key)))
             JOIN public.dim_competition comp ON ((comp.competition_key = f.competition_key)))
             JOIN public.dim_season s ON ((s.season_key = f.season_key)))) st ON (((st.club_name = k.club_name) AND (st.competition_name = k.competition_name) AND (st.season_year = k.season_year))));


--
-- Name: vw_player_season_rates; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_player_season_rates AS
 WITH base AS (
         SELECT k.stat_key,
            k.player_key,
            k.api_player_id,
            k.player_name,
            k.birth_date,
            k.season_year,
            k.season_label,
            k.club_name,
            k.competition_name,
            k.competition_country,
            k.level_tier,
            k.position_name,
            k.age_category,
            k.age_at_season_start,
            k.minutes,
            k.appearances,
            k.lineups,
            k.rating,
            k.goals,
            k.assists,
            k.shots_total,
            k.shots_on,
            k.passes_key,
            k.tackles,
            k.interceptions,
            k.blocks,
            k.duels_total,
            k.duels_won,
            k.dribbles_attempts,
            k.dribbles_success,
            k.saves,
            k.goals_conceded,
            k.enough_minutes,
            k.goals_p90,
            k.assists_p90,
            k.shots_p90,
            k.key_passes_p90,
            k.tackles_p90,
            k.interceptions_p90,
            k.defensive_actions_p90,
            k.goals_conceded_p90,
            k.saves_p90,
            k.duels_won_pct,
            k.dribble_success_pct,
            k.shots_on_target_pct,
            k.save_pct_approx,
                CASE
                    WHEN (k.position_name = 'Forward'::text) THEN 'Attacker'::text
                    ELSE k.position_name
                END AS pos
           FROM public.vw_player_season_kpi k
        )
 SELECT api_player_id,
    max(player_name) AS player_name,
    season_year,
    max(season_label) AS season_label,
    sum(minutes) AS minutes,
    (sum((rating * (minutes)::numeric)) FILTER (WHERE ((rating IS NOT NULL) AND (minutes > 0))) / (NULLIF(sum(minutes) FILTER (WHERE ((rating IS NOT NULL) AND (minutes > 0))), 0))::numeric) AS rating,
    (((sum(goals))::numeric * 90.0) / (NULLIF(sum(minutes), 0))::numeric) AS goals_p90,
    (((sum(assists))::numeric * 90.0) / (NULLIF(sum(minutes), 0))::numeric) AS assists_p90,
    max(age_at_season_start) AS age_at_season_start
   FROM base
  GROUP BY api_player_id, season_year;


--
-- Name: vw_scouting_kpi_long; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_scouting_kpi_long AS
 WITH q AS (
         SELECT vw_player_agg.api_player_id,
            vw_player_agg.player_name,
            vw_player_agg.first_season,
            vw_player_agg.last_season,
            vw_player_agg.seasons,
            vw_player_agg.minutes,
            vw_player_agg.goals,
            vw_player_agg.assists,
            vw_player_agg.shots_total,
            vw_player_agg.passes_key,
            vw_player_agg.tackles,
            vw_player_agg.interceptions,
            vw_player_agg.duels_total,
            vw_player_agg.duels_won,
            vw_player_agg.dribbles_attempts,
            vw_player_agg.dribbles_success,
            vw_player_agg.saves,
            vw_player_agg.goals_conceded,
            vw_player_agg.rating,
            vw_player_agg."position",
            vw_player_agg.club,
            vw_player_agg.age,
            vw_player_agg.age_category,
            vw_player_agg.birth_date,
            vw_player_agg.goals_p90,
            vw_player_agg.assists_p90,
            vw_player_agg.shots_p90,
            vw_player_agg.key_passes_p90,
            vw_player_agg.tackles_p90,
            vw_player_agg.interceptions_p90,
            vw_player_agg.defensive_actions_p90,
            vw_player_agg.saves_p90,
            vw_player_agg.conceded_p90,
            vw_player_agg.duels_won_pct,
            vw_player_agg.dribble_success_pct,
            vw_player_agg.save_pct,
            vw_player_agg.gk_suspect,
            vw_player_agg.age_band,
            vw_player_agg.eligibility_status
           FROM public.vw_player_agg
          WHERE ((COALESCE(vw_player_agg.minutes, (0)::bigint))::numeric >= ( SELECT cfg_params.value
                   FROM public.cfg_params
                  WHERE (cfg_params.name = 'min_minutes'::text)))
        ), long AS (
         SELECT q.api_player_id,
            q.player_name,
            q."position",
            w.kpi,
            w.kpi_label,
            w.higher_is_better,
            w.weight,
            v.value
           FROM ((q
             JOIN public.cfg_score_weights w ON ((w.position_name = q."position")))
             JOIN LATERAL ( VALUES ('goals_p90'::text,q.goals_p90), ('assists_p90'::text,q.assists_p90), ('shots_p90'::text,q.shots_p90), ('key_passes_p90'::text,q.key_passes_p90), ('tackles_p90'::text,q.tackles_p90), ('interceptions_p90'::text,q.interceptions_p90), ('defensive_actions_p90'::text,q.defensive_actions_p90), ('saves_p90'::text,q.saves_p90), ('conceded_p90'::text,q.conceded_p90), ('duels_won_pct'::text,q.duels_won_pct), ('dribble_success_pct'::text,q.dribble_success_pct), ('save_pct'::text,q.save_pct), ('rating'::text,q.rating)) v(kpi, value) ON ((v.kpi = w.kpi)))
        ), ranked AS (
         SELECT long.api_player_id,
            long.kpi,
                CASE
                    WHEN long.higher_is_better THEN ((100)::double precision * cume_dist() OVER (PARTITION BY long."position", long.kpi ORDER BY long.value))
                    ELSE ((100)::double precision * cume_dist() OVER (PARTITION BY long."position", long.kpi ORDER BY long.value DESC))
                END AS percentile,
            count(*) OVER (PARTITION BY long."position", long.kpi) AS peer_group_size
           FROM long
          WHERE (long.value IS NOT NULL)
        )
 SELECT l.api_player_id,
    l.player_name,
    l."position",
    l.kpi,
    l.kpi_label,
    l.higher_is_better,
    l.weight,
    l.value,
    r.percentile,
    r.peer_group_size
   FROM (long l
     LEFT JOIN ranked r ON (((r.api_player_id = l.api_player_id) AND (r.kpi = l.kpi))));


--
-- Name: vw_scouting_players; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_scouting_players AS
 WITH score AS (
         SELECT vw_scouting_kpi_long.api_player_id,
            (sum((vw_scouting_kpi_long.percentile * (vw_scouting_kpi_long.weight)::double precision)) FILTER (WHERE ((vw_scouting_kpi_long.percentile IS NOT NULL) AND (vw_scouting_kpi_long.weight > (0)::numeric))) / (NULLIF(sum(vw_scouting_kpi_long.weight) FILTER (WHERE ((vw_scouting_kpi_long.percentile IS NOT NULL) AND (vw_scouting_kpi_long.weight > (0)::numeric))), (0)::numeric))::double precision) AS score_raw,
            count(*) FILTER (WHERE ((vw_scouting_kpi_long.percentile IS NOT NULL) AND (vw_scouting_kpi_long.weight > (0)::numeric))) AS kpis_available,
            count(*) FILTER (WHERE (vw_scouting_kpi_long.weight > (0)::numeric)) AS kpis_total,
            min(vw_scouting_kpi_long.peer_group_size) AS peer_group_size
           FROM public.vw_scouting_kpi_long
          GROUP BY vw_scouting_kpi_long.api_player_id
        ), top_reasons AS (
         SELECT t.api_player_id,
            string_agg((((((t.kpi_label || ' '::text) || round(t.value, 2)) || ' (P'::text) || round(t.percentile)) || ')'::text), '; '::text ORDER BY t.percentile DESC) AS why
           FROM ( SELECT vw_scouting_kpi_long.api_player_id,
                    vw_scouting_kpi_long.player_name,
                    vw_scouting_kpi_long."position",
                    vw_scouting_kpi_long.kpi,
                    vw_scouting_kpi_long.kpi_label,
                    vw_scouting_kpi_long.higher_is_better,
                    vw_scouting_kpi_long.weight,
                    vw_scouting_kpi_long.value,
                    vw_scouting_kpi_long.percentile,
                    vw_scouting_kpi_long.peer_group_size,
                    row_number() OVER (PARTITION BY vw_scouting_kpi_long.api_player_id ORDER BY vw_scouting_kpi_long.percentile DESC) AS rn
                   FROM public.vw_scouting_kpi_long
                  WHERE (vw_scouting_kpi_long.percentile >= (70)::double precision)) t
          WHERE (t.rn <= 2)
          GROUP BY t.api_player_id
        ), season_trend AS (
         SELECT vw_player_season_rates.api_player_id,
            ((array_agg(vw_player_season_rates.rating ORDER BY vw_player_season_rates.season_year))[count(*)] - (array_agg(vw_player_season_rates.rating ORDER BY vw_player_season_rates.season_year))[1]) AS rating_trend,
            stddev_samp(vw_player_season_rates.rating) AS rating_consistency,
            count(*) AS seasons_rated
           FROM public.vw_player_season_rates
          WHERE ((COALESCE(vw_player_season_rates.minutes, (0)::bigint) >= 225) AND (vw_player_season_rates.rating IS NOT NULL))
          GROUP BY vw_player_season_rates.api_player_id
         HAVING (count(*) >= 2)
        ), joined AS (
         SELECT a.api_player_id,
            a.player_name,
            a.first_season,
            a.last_season,
            a.seasons,
            a.minutes,
            a.goals,
            a.assists,
            a.shots_total,
            a.passes_key,
            a.tackles,
            a.interceptions,
            a.duels_total,
            a.duels_won,
            a.dribbles_attempts,
            a.dribbles_success,
            a.saves,
            a.goals_conceded,
            a.rating,
            a."position",
            a.club,
            a.age,
            a.age_category,
            a.birth_date,
            a.goals_p90,
            a.assists_p90,
            a.shots_p90,
            a.key_passes_p90,
            a.tackles_p90,
            a.interceptions_p90,
            a.defensive_actions_p90,
            a.saves_p90,
            a.conceded_p90,
            a.duels_won_pct,
            a.dribble_success_pct,
            a.save_pct,
            a.gk_suspect,
            a.age_band,
            a.eligibility_status,
                CASE
                    WHEN (COALESCE(sc.kpis_available, (0)::bigint) >= 2) THEN sc.score_raw
                    ELSE NULL::double precision
                END AS score,
            COALESCE(sc.kpis_available, (0)::bigint) AS kpis_available,
            COALESCE(sc.kpis_total, (0)::bigint) AS kpis_total,
            sc.peer_group_size,
            tr.why,
            st.rating_trend,
            st.rating_consistency,
            ((a.minutes)::numeric >= ( SELECT cfg_params.value
                   FROM public.cfg_params
                  WHERE (cfg_params.name = 'min_minutes'::text))) AS qualified
           FROM (((public.vw_player_agg a
             LEFT JOIN score sc ON ((sc.api_player_id = a.api_player_id)))
             LEFT JOIN top_reasons tr ON ((tr.api_player_id = a.api_player_id)))
             LEFT JOIN season_trend st ON ((st.api_player_id = a.api_player_id)))
        ), leveled AS (
         SELECT j.api_player_id,
            j.player_name,
            j.first_season,
            j.last_season,
            j.seasons,
            j.minutes,
            j.goals,
            j.assists,
            j.shots_total,
            j.passes_key,
            j.tackles,
            j.interceptions,
            j.duels_total,
            j.duels_won,
            j.dribbles_attempts,
            j.dribbles_success,
            j.saves,
            j.goals_conceded,
            j.rating,
            j."position",
            j.club,
            j.age,
            j.age_category,
            j.birth_date,
            j.goals_p90,
            j.assists_p90,
            j.shots_p90,
            j.key_passes_p90,
            j.tackles_p90,
            j.interceptions_p90,
            j.defensive_actions_p90,
            j.saves_p90,
            j.conceded_p90,
            j.duels_won_pct,
            j.dribble_success_pct,
            j.save_pct,
            j.gk_suspect,
            j.age_band,
            j.eligibility_status,
            j.score,
            j.kpis_available,
            j.kpis_total,
            j.peer_group_size,
            j.why,
            j.rating_trend,
            j.rating_consistency,
            j.qualified,
                CASE
                    WHEN (NOT COALESCE(j.qualified, false)) THEN '-1'::integer
                    ELSE GREATEST((
                    CASE
                        WHEN (j.minutes >= 1800) THEN 2
                        WHEN (j.minutes >= 900) THEN 1
                        ELSE 0
                    END -
                    CASE
                        WHEN ((j.kpis_total > 0) AND ((j.kpis_available)::numeric < (0.6 * (j.kpis_total)::numeric))) THEN 1
                        ELSE 0
                    END), 0)
                END AS level,
            avg(j.rating) FILTER (WHERE j.qualified) OVER (PARTITION BY j."position", j.age_band) AS peer_avg_rating,
            count(*) FILTER (WHERE j.qualified) OVER (PARTITION BY j."position", j.age_band) AS peers_same_age_band
           FROM joined j
        )
 SELECT api_player_id,
    player_name,
    first_season,
    last_season,
    seasons,
    minutes,
    goals,
    assists,
    shots_total,
    passes_key,
    tackles,
    interceptions,
    duels_total,
    duels_won,
    dribbles_attempts,
    dribbles_success,
    saves,
    goals_conceded,
    rating,
    "position",
    club,
    age,
    age_category,
    birth_date,
    goals_p90,
    assists_p90,
    shots_p90,
    key_passes_p90,
    tackles_p90,
    interceptions_p90,
    defensive_actions_p90,
    saves_p90,
    conceded_p90,
    duels_won_pct,
    dribble_success_pct,
    save_pct,
    gk_suspect,
    age_band,
    eligibility_status,
    score,
    kpis_available,
    kpis_total,
    peer_group_size,
    why,
    rating_trend,
    rating_consistency,
    qualified,
    level,
    peer_avg_rating,
    peers_same_age_band,
        CASE level
            WHEN 2 THEN 'High'::text
            WHEN 1 THEN 'Medium'::text
            WHEN 0 THEN 'Low'::text
            ELSE 'Insufficient'::text
        END AS confidence_level,
    round((rating - peer_avg_rating), 2) AS rating_gap_vs_age_peers,
        CASE
            WHEN (score IS NULL) THEN 'Insufficient data'::text
            WHEN ((score >= (( SELECT cfg_params.value
               FROM public.cfg_params
              WHERE (cfg_params.name = 'priority_score'::text)))::double precision) AND (level >= 1)) THEN 'Priority'::text
            WHEN (score >= (( SELECT cfg_params.value
               FROM public.cfg_params
              WHERE (cfg_params.name = 'watch_score'::text)))::double precision) THEN 'Watch'::text
            ELSE 'Standard'::text
        END AS monitoring_priority
   FROM leveled l;


--
-- Name: dim_age_category age_category_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_age_category ALTER COLUMN age_category_key SET DEFAULT nextval('public.dim_age_category_age_category_key_seq'::regclass);


--
-- Name: dim_club club_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_club ALTER COLUMN club_key SET DEFAULT nextval('public.dim_club_club_key_seq'::regclass);


--
-- Name: dim_competition competition_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_competition ALTER COLUMN competition_key SET DEFAULT nextval('public.dim_competition_competition_key_seq'::regclass);


--
-- Name: dim_player player_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_player ALTER COLUMN player_key SET DEFAULT nextval('public.dim_player_player_key_seq'::regclass);


--
-- Name: dim_position position_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_position ALTER COLUMN position_key SET DEFAULT nextval('public.dim_position_position_key_seq'::regclass);


--
-- Name: dim_season season_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_season ALTER COLUMN season_key SET DEFAULT nextval('public.dim_season_season_key_seq'::regclass);


--
-- Name: dim_source source_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_source ALTER COLUMN source_key SET DEFAULT nextval('public.dim_source_source_key_seq'::regclass);


--
-- Name: etl_audit run_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_audit ALTER COLUMN run_id SET DEFAULT nextval('public.etl_audit_run_id_seq'::regclass);


--
-- Name: etl_missing_value missing_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_missing_value ALTER COLUMN missing_id SET DEFAULT nextval('public.etl_missing_value_missing_id_seq'::regclass);


--
-- Name: etl_rejected reject_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_rejected ALTER COLUMN reject_id SET DEFAULT nextval('public.etl_rejected_reject_id_seq'::regclass);


--
-- Name: fact_player_season_stats stat_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats ALTER COLUMN stat_key SET DEFAULT nextval('public.fact_player_season_stats_stat_key_seq'::regclass);


--
-- Name: fact_team_standings standing_key; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings ALTER COLUMN standing_key SET DEFAULT nextval('public.fact_team_standings_standing_key_seq'::regclass);


--
-- Name: cfg_params cfg_params_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cfg_params
    ADD CONSTRAINT cfg_params_pkey PRIMARY KEY (name);


--
-- Name: cfg_score_weights cfg_score_weights_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cfg_score_weights
    ADD CONSTRAINT cfg_score_weights_pkey PRIMARY KEY (position_name, kpi);


--
-- Name: dim_age_category dim_age_category_category_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_age_category
    ADD CONSTRAINT dim_age_category_category_name_key UNIQUE (category_name);


--
-- Name: dim_age_category dim_age_category_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_age_category
    ADD CONSTRAINT dim_age_category_pkey PRIMARY KEY (age_category_key);


--
-- Name: dim_club dim_club_api_team_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_club
    ADD CONSTRAINT dim_club_api_team_id_key UNIQUE (api_team_id);


--
-- Name: dim_club dim_club_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_club
    ADD CONSTRAINT dim_club_pkey PRIMARY KEY (club_key);


--
-- Name: dim_competition dim_competition_api_league_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_competition
    ADD CONSTRAINT dim_competition_api_league_id_key UNIQUE (api_league_id);


--
-- Name: dim_competition dim_competition_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_competition
    ADD CONSTRAINT dim_competition_pkey PRIMARY KEY (competition_key);


--
-- Name: dim_player dim_player_api_player_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_player
    ADD CONSTRAINT dim_player_api_player_id_key UNIQUE (api_player_id);


--
-- Name: dim_player dim_player_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_player
    ADD CONSTRAINT dim_player_pkey PRIMARY KEY (player_key);


--
-- Name: dim_position dim_position_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_position
    ADD CONSTRAINT dim_position_pkey PRIMARY KEY (position_key);


--
-- Name: dim_position dim_position_position_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_position
    ADD CONSTRAINT dim_position_position_name_key UNIQUE (position_name);


--
-- Name: dim_season dim_season_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_season
    ADD CONSTRAINT dim_season_pkey PRIMARY KEY (season_key);


--
-- Name: dim_season dim_season_season_year_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_season
    ADD CONSTRAINT dim_season_season_year_key UNIQUE (season_year);


--
-- Name: dim_source dim_source_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_source
    ADD CONSTRAINT dim_source_pkey PRIMARY KEY (source_key);


--
-- Name: dim_source dim_source_source_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dim_source
    ADD CONSTRAINT dim_source_source_name_key UNIQUE (source_name);


--
-- Name: etl_audit etl_audit_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_audit
    ADD CONSTRAINT etl_audit_pkey PRIMARY KEY (run_id);


--
-- Name: etl_missing_value etl_missing_value_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_missing_value
    ADD CONSTRAINT etl_missing_value_pkey PRIMARY KEY (missing_id);


--
-- Name: etl_rejected etl_rejected_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_rejected
    ADD CONSTRAINT etl_rejected_pkey PRIMARY KEY (reject_id);


--
-- Name: fact_player_season_stats fact_player_season_stats_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_pkey PRIMARY KEY (stat_key);


--
-- Name: fact_team_standings fact_team_standings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT fact_team_standings_pkey PRIMARY KEY (standing_key);


--
-- Name: fact_player_season_stats uq_player_season_grain; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT uq_player_season_grain UNIQUE (player_key, club_key, competition_key, season_key);


--
-- Name: fact_team_standings uq_standings_grain; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT uq_standings_grain UNIQUE (club_key, competition_key, season_key);


--
-- Name: ix_fact_player; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_fact_player ON public.fact_player_season_stats USING btree (player_key);


--
-- Name: ix_fact_position; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_fact_position ON public.fact_player_season_stats USING btree (position_key);


--
-- Name: ix_fact_season; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_fact_season ON public.fact_player_season_stats USING btree (season_key);


--
-- Name: ix_missing_field; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_missing_field ON public.etl_missing_value USING btree (field_name, missing_reason);


--
-- Name: ix_missing_run; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_missing_run ON public.etl_missing_value USING btree (run_id);


--
-- Name: etl_missing_value etl_missing_value_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_missing_value
    ADD CONSTRAINT etl_missing_value_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.etl_audit(run_id);


--
-- Name: etl_rejected etl_rejected_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.etl_rejected
    ADD CONSTRAINT etl_rejected_run_id_fkey FOREIGN KEY (run_id) REFERENCES public.etl_audit(run_id);


--
-- Name: fact_player_season_stats fact_player_season_stats_age_category_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_age_category_key_fkey FOREIGN KEY (age_category_key) REFERENCES public.dim_age_category(age_category_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_club_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_club_key_fkey FOREIGN KEY (club_key) REFERENCES public.dim_club(club_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_competition_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_competition_key_fkey FOREIGN KEY (competition_key) REFERENCES public.dim_competition(competition_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_player_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_player_key_fkey FOREIGN KEY (player_key) REFERENCES public.dim_player(player_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_position_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_position_key_fkey FOREIGN KEY (position_key) REFERENCES public.dim_position(position_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_season_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_season_key_fkey FOREIGN KEY (season_key) REFERENCES public.dim_season(season_key);


--
-- Name: fact_player_season_stats fact_player_season_stats_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_player_season_stats
    ADD CONSTRAINT fact_player_season_stats_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.dim_source(source_key);


--
-- Name: fact_team_standings fact_team_standings_club_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT fact_team_standings_club_key_fkey FOREIGN KEY (club_key) REFERENCES public.dim_club(club_key);


--
-- Name: fact_team_standings fact_team_standings_competition_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT fact_team_standings_competition_key_fkey FOREIGN KEY (competition_key) REFERENCES public.dim_competition(competition_key);


--
-- Name: fact_team_standings fact_team_standings_season_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT fact_team_standings_season_key_fkey FOREIGN KEY (season_key) REFERENCES public.dim_season(season_key);


--
-- Name: fact_team_standings fact_team_standings_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.fact_team_standings
    ADD CONSTRAINT fact_team_standings_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.dim_source(source_key);


--
-- PostgreSQL database dump complete
--

\unrestrict opGfx69XjXEni9XlubD5tnZuwDcrITHNQbxAWzfYJPP0B6hNNRFi2UYzXyCVHfF
