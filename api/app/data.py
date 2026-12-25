"""Data access. PostgreSQL when PG_PASSWORD is set, otherwise the CSV snapshot in exports/
(created by pipeline/export_warehouse.py). Same columns either way."""
import os
import time
import warnings
from pathlib import Path

import pandas as pd

from .scoring import prepare

ROOT = Path(__file__).resolve().parents[2]
SNAP = ROOT / "exports"
_cache: dict = {"t": 0, "v": None}


def _from_postgres():
    import psycopg2
    warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
    c = psycopg2.connect(host=os.getenv("PG_HOST", "localhost"), port=os.getenv("PG_PORT", "5432"),
                         dbname=os.getenv("PG_DB", "artagi_dw"), user=os.getenv("PG_USER", "postgres"),
                         password=os.environ["PG_PASSWORD"])
    q = lambda s: pd.read_sql_query(s, c)
    out = (q("SELECT * FROM vw_player_season_kpi"),
           q("""SELECT c.club_name, comp.competition_name, s.season_year, f.rank_position AS club_rank,
                       f.points AS club_points FROM fact_team_standings f
                JOIN dim_club c USING (club_key) JOIN dim_competition comp USING (competition_key)
                JOIN dim_season s USING (season_key)"""),
           q("SELECT * FROM etl_audit ORDER BY run_id DESC LIMIT 15"),
           q("""SELECT reason, COUNT(*) AS rows
                  FROM etl_rejected
                  WHERE run_id = (SELECT MAX(run_id) FROM etl_audit)
                  GROUP BY reason
                  ORDER BY rows DESC"""))
    c.close()
    return (*out, "PostgreSQL (live)")


def _from_snapshot():
    r = lambda n: pd.read_csv(SNAP / f"{n}.csv", encoding="utf-8-sig")
    kpi, audit, rej = r("vw_player_season_kpi"), r("etl_audit"), r("etl_rejected")
    st = pd.DataFrame(columns=["club_name", "competition_name", "season_year", "club_rank", "club_points"])
    stamp = (SNAP / "README_export.txt").read_text(encoding="utf-8").splitlines()[1].replace("Created: ", "")
    latest_run = pd.to_numeric(audit["run_id"], errors="coerce").max()
    if pd.notna(latest_run) and "run_id" in rej.columns:
        rej = rej[pd.to_numeric(rej["run_id"], errors="coerce") == latest_run]
    else:
        rej = rej.iloc[0:0]

    rejection_summary = (
        rej.groupby("reason").size().rename("rows")
        .reset_index().sort_values("rows", ascending=False)
    )

    return (kpi, st, audit.sort_values("run_id", ascending=False).head(15),
            rejection_summary,
            f"CSV snapshot of the warehouse ({stamp})")


def load():
    if _cache["v"] is None or time.time() - _cache["t"] > 300:
        kpi, st, audit, rej, source = _from_postgres() if os.getenv("PG_PASSWORD") else _from_snapshot()
        for col in ("club_rank", "club_points"):
            st[col] = pd.to_numeric(st[col], errors="coerce")
        _cache.update(t=time.time(), v=(prepare(kpi), st, audit, rej, source))
    return _cache["v"]


def missingness():
    """Field-level missingness reasons from PostgreSQL or an exported snapshot."""
    columns = ["dataset", "field_name", "missing_reason", "missing_count", "affected_records"]
    if os.getenv("PG_PASSWORD"):
        import psycopg2
        c = psycopg2.connect(host=os.getenv("PG_HOST", "localhost"), port=os.getenv("PG_PORT", "5432"),
                             dbname=os.getenv("PG_DB", "artagi_dw"), user=os.getenv("PG_USER", "postgres"),
                             password=os.environ["PG_PASSWORD"])
        try:
            return pd.read_sql_query(
                """SELECT dataset, field_name, missing_reason,
                          SUM(missing_count) AS missing_count,
                          SUM(affected_records) AS affected_records
                   FROM vw_data_quality_missingness
                   WHERE run_id = (SELECT MAX(run_id) FROM etl_missing_value)
                   GROUP BY dataset, field_name, missing_reason
                   ORDER BY missing_count DESC""", c
            )
        finally:
            c.close()
    path = SNAP / "vw_data_quality_missingness.csv"
    if path.exists():
        frame = pd.read_csv(path, encoding="utf-8-sig")
        if "run_id" in frame.columns and not frame.empty:
            frame = frame[frame["run_id"] == frame["run_id"].max()]
        return frame
    return pd.DataFrame(columns=columns)
