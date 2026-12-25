"""
9ARTAGI Football Intelligence - Step 7: team standings (second fact table).

Fills fact_team_standings, so the warehouse is a real constellation: two fact
tables (player statistics, team standings) sharing the dimensions club,
competition, season and source.

Why standings: they give the competition context of every player. A rating in a
league where the club finished 2nd is not the same evidence as one from a club
fighting relegation, and the standings let the dashboards show that.

Three sections in one file (the same ETL logic as the other steps):
  EXTRACT   GET /standings?league=..&season=.. for the 10 club leagues where the
            players spent most minutes. 1 request per league-season, cached in
            ./data/raw/, capped per run (free plan: 100 requests/day).
  TRANSFORM Pandas: flatten the JSON, keep one row per club x league x season.
  LOAD      pygramETL into fact_team_standings (insert new, update changed,
            leave identical rows alone: idempotent).

Environment variables: API_FOOTBALL_KEY, PG_PASSWORD (PG_HOST, PG_PORT, PG_DB, PG_USER optional).
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import psycopg2
import pygrametl
import requests
from pygrametl.tables import CachedDimension, FactTable

BASE_URL = "https://v3.football.api-sports.io"
SEASONS = [2022, 2023, 2024]
TOP_N = 10               # number of leagues
MAX_CALLS = 40           # real API requests per run; rerun tomorrow for the rest
STOP_BELOW = 5
PAUSE_SECONDS = 6.5
# Competitions whose name contains one of these words have no league table
NOT_A_LEAGUE = ("cup", "copa", "coupe", "friendl", "qualif", "nations", "champions", "europa",
                "conference", "supercup", "super cup", "supercopa", "trophy", "play-off", "playoff",
                "u19", "u20", "u21", "u23", "women", "olympic", "world", "pokal", "shield", "reserve")

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)
FILE_RE = re.compile(r"^(\d{8}T\d{6}Z)_standings_league-(\d+)_season-(\d{4})\.json$")

api_key = os.environ.get("API_FOOTBALL_KEY")
pg_password = os.environ.get("PG_PASSWORD")
if not pg_password:
    sys.exit("Set PG_PASSWORD first:  $env:PG_PASSWORD='your_password'")
HEADERS = {"x-apisports-key": api_key} if api_key else {}


def to_int(v):
    return None if v is None or (not isinstance(v, str) and pd.isna(v)) else int(v)


def same(a, b):
    if a is None or b is None:
        return a is None and b is None
    return a == b


conn = psycopg2.connect(host=os.environ.get("PG_HOST", "localhost"), port=os.environ.get("PG_PORT", "5432"),
                        dbname=os.environ.get("PG_DB", "artagi_dw"), user=os.environ.get("PG_USER", "postgres"),
                        password=pg_password)
dw = pygrametl.ConnectionWrapper(connection=conn)
cur = conn.cursor()
cur.execute("INSERT INTO etl_audit (step, status) VALUES ('load_team_standings', 'running') RETURNING run_id")
run_id = cur.fetchone()[0]
conn.commit()

# ================================================================== EXTRACT
# Pick the leagues from the warehouse itself: most minutes first, cups and friendlies skipped
cur.execute("""
    SELECT c.api_league_id, c.competition_name, c.country, SUM(f.minutes) AS minutes
    FROM fact_player_season_stats f
    JOIN dim_competition c ON c.competition_key = f.competition_key
    WHERE c.country IS NOT NULL AND c.country <> 'World'
    GROUP BY c.api_league_id, c.competition_name, c.country
    ORDER BY minutes DESC NULLS LAST""")
leagues = [r for r in cur.fetchall() if not any(w in r[1].lower() for w in NOT_A_LEAGUE)][:TOP_N]
print("Leagues selected (most minutes first):")
for league_id, name, country, minutes in leagues:
    print(f"  {league_id:>5}  {name:<28} {country:<14} {int(minutes or 0):,} min")

calls, stopped = 0, False
for league_id, name, country, _ in leagues:
    for season in SEASONS:
        if any(RAW_DIR.glob(f"*_standings_league-{league_id}_season-{season}.json")):
            continue                                       # already saved: free
        if not api_key:
            print("  No API_FOOTBALL_KEY: using cached standings only.")
            stopped = True
            break
        response = requests.get(BASE_URL + "/standings", headers=HEADERS,
                                params={"league": league_id, "season": season}, timeout=30)
        data = response.json()
        errors = data.get("errors")
        if isinstance(errors, dict) and any(k in errors for k in ("rateLimit", "requests")):
            print(f"  Limit reached ({errors}). Stopping; rerun later.")
            stopped = True
            break
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = RAW_DIR / f"{stamp}_standings_league-{league_id}_season-{season}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        calls += 1
        left = response.headers.get("x-ratelimit-requests-remaining")
        print(f"  {name} {season}: {data.get('results')} result(s) | left today: {left}")
        if errors:
            print(f"    ERRORS {errors}")
        if (left and left.isdigit() and int(left) < STOP_BELOW) or calls >= MAX_CALLS:
            print("  Request cap or quota reached for this run. Stopping safely.")
            stopped = True
            break
        time.sleep(PAUSE_SECONDS)
    if stopped:
        break

# ================================================================== TRANSFORM
rows = []
for league_id, name, country, _ in leagues:
    for season in SEASONS:
        files = sorted(RAW_DIR.glob(f"*_standings_league-{league_id}_season-{season}.json"))
        if not files:
            continue
        m = FILE_RE.match(files[-1].name)
        payload = json.loads(files[-1].read_text(encoding="utf-8"))
        for item in payload.get("response") or []:
            for group in (item.get("league") or {}).get("standings") or []:
                for t in group:
                    all_ = t.get("all") or {}
                    goals = all_.get("goals") or {}
                    rows.append({
                        "api_league_id": league_id, "season": season,
                        "api_team_id": (t.get("team") or {}).get("id"),
                        "club_name": (t.get("team") or {}).get("name"),
                        "rank_position": t.get("rank"), "points": t.get("points"),
                        "played": all_.get("played"), "wins": all_.get("win"),
                        "draws": all_.get("draw"), "losses": all_.get("lose"),
                        "goals_for": goals.get("for"), "goals_against": goals.get("against"),
                        "extracted_at": datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc),
                        "source_file": files[-1].name,
                    })
df = pd.DataFrame(rows)
rejected = 0
if not df.empty:
    before = len(df)
    df = df.dropna(subset=["api_team_id"])                 # a standing without a club is unusable
    # a club can appear in several groups of one competition: keep the table with most games
    df = (df.sort_values("played", ascending=False, na_position="last")
            .drop_duplicates(["api_team_id", "api_league_id", "season"], keep="first"))
    rejected = before - len(df)
print(f"\nTransform: {len(df)} standing rows ({rejected} rejected or merged duplicates)")

# ================================================================== LOAD
club_dim = CachedDimension(name="dim_club", key="club_key",
                           attributes=["api_team_id", "club_name"], lookupatts=["api_team_id"])
comp_dim = CachedDimension(name="dim_competition", key="competition_key",
                           attributes=["api_league_id", "competition_name", "country"],
                           lookupatts=["api_league_id"])
season_dim = CachedDimension(name="dim_season", key="season_key",
                             attributes=["season_year", "season_label"], lookupatts=["season_year"])
source_dim = CachedDimension(name="dim_source", key="source_key",
                             attributes=["source_name", "source_type"], lookupatts=["source_name"])
MEASURES = ["rank_position", "points", "played", "wins", "draws", "losses", "goals_for", "goals_against"]
fact = FactTable(name="fact_team_standings", keyrefs=["club_key", "competition_key", "season_key"],
                 measures=["source_key"] + MEASURES + ["extracted_at", "source_file", "etl_run_id"])

inserted = updated = unchanged = 0
try:
    source_key = source_dim.lookup({"source_name": "api_football"})
    for _, r in df.iterrows():
        competition_key = comp_dim.lookup({"api_league_id": int(r["api_league_id"])})
        season_key = season_dim.lookup({"season_year": int(r["season"])})
        if competition_key is None or season_key is None:
            continue
        club_key = club_dim.ensure({"api_team_id": int(r["api_team_id"]),
                                    "club_name": r["club_name"] or "Unknown"})
        row = {"club_key": club_key, "competition_key": competition_key, "season_key": season_key,
               "source_key": source_key, "extracted_at": r["extracted_at"],
               "source_file": r["source_file"], "etl_run_id": run_id}
        for m in MEASURES:
            row[m] = to_int(r[m])
        existing = fact.lookup(row)
        if existing is None:
            fact.insert(row)
            inserted += 1
        elif any(not same(existing[m], row[m]) for m in MEASURES):
            cols = MEASURES + ["extracted_at", "source_file", "etl_run_id"]
            cur.execute("UPDATE fact_team_standings SET " + ", ".join(f"{c} = %s" for c in cols)
                        + " WHERE club_key=%s AND competition_key=%s AND season_key=%s",
                        [row[c] for c in cols] + [club_key, competition_key, season_key])
            updated += 1
        else:
            unchanged += 1
    dw.commit()
    final_status = "partial" if stopped or df.empty else "success"
    cur.execute("UPDATE etl_audit SET finished_at = now(), rows_read = %s, rows_loaded = %s, "
                "rows_rejected = %s, status = %s, message = %s WHERE run_id = %s",
                (len(df), inserted + updated, rejected, final_status,
                 f"inserted={inserted}, updated={updated}, unchanged={unchanged}; "
                 f"api_calls={calls}; quota_or_missing_data={stopped or df.empty}", run_id))
    conn.commit()
except Exception as error:
    conn.rollback()
    cur.execute("UPDATE etl_audit SET finished_at = now(), status = 'failed', message = %s WHERE run_id = %s",
                (str(error)[:500], run_id))
    conn.commit()
    raise

cur.execute("SELECT count(*) FROM fact_team_standings")
print(f"Load finished (run {run_id}): inserted={inserted}, updated={updated}, unchanged={unchanged}")
print(f"  fact_team_standings: {cur.fetchone()[0]} rows")
print("PARTIAL: some standings could not be retrieved; rerun after API quota reset."
      if stopped or df.empty else "All selected league-seasons processed.")
conn.close()
if stopped or df.empty:
    sys.exit(2)  # partial completion; not a successful full standings refresh
