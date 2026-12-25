"""
9ARTAGI Football Intelligence - export the whole warehouse for analysis.

Run (from the 9artagi_bi folder):
    $env:PG_PASSWORD='your_password'
    python export_warehouse.py

It creates the folder ./export and one file artagi_export_<date_time>.zip containing:
  - every table and view of the warehouse as CSV (actual records)
  - 00_inventory.csv          tables/views and their number of rows
  - 01_columns.csv            every column: type, non-null count, % missing
  - 02_season_distribution.csv   records, players, ratings, goals, minutes per season
  - 03_rejected_summary.csv / 03_rejected_detail.csv   why rows were rejected, with player and league
  - project_files/            candidates, resolution log, cleaned data, last pipeline log
  - README_export.txt         server version, date, counts

Nothing secret is written: no password, no API key. Upload the ZIP in the chat.
"""

import os
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import psycopg2

password = os.environ.get("PG_PASSWORD")
if not password:
    sys.exit("Set your PostgreSQL password first:  $env:PG_PASSWORD='your_password'")

conn = psycopg2.connect(host=os.environ.get("PG_HOST", "localhost"), port=os.environ.get("PG_PORT", "5432"),
                        dbname=os.environ.get("PG_DB", "artagi_dw"), user=os.environ.get("PG_USER", "postgres"),
                        password=password)
conn.autocommit = True          # one failing query must not block the following ones
cur = conn.cursor()

OUT = Path("exports")
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir()
notes = []


def copy_query_to_csv(sql, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        cur.copy_expert(f"COPY ({sql}) TO STDOUT WITH CSV HEADER", f)


def safe(label, action):
    try:
        action()
        print(f"  ok   {label}")
    except Exception as error:   # keep going, report at the end
        notes.append(f"{label}: {str(error).strip().splitlines()[0]}")
        print(f"  FAIL {label}: {str(error).strip().splitlines()[0]}")


cur.execute("SELECT version()")
server_version = cur.fetchone()[0]
cur.execute("""SELECT table_name, table_type FROM information_schema.tables
               WHERE table_schema = 'public' ORDER BY table_type, table_name""")
relations = cur.fetchall()
print(f"{len(relations)} tables and views found\n")

# 1. every table and view as CSV, plus the inventory and the column profile
inventory, columns_profile = [], []
for name, table_type in relations:
    safe(f"export {name}", lambda n=name: copy_query_to_csv(f'SELECT * FROM "{n}"', OUT / f"{n}.csv"))
    try:
        cur.execute(f'SELECT count(*) FROM "{name}"')
        rows = cur.fetchone()[0]
        cur.execute("""SELECT ordinal_position, column_name, data_type FROM information_schema.columns
                       WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position""", (name,))
        cols = cur.fetchall()
        inventory.append((name, "view" if table_type == "VIEW" else "table", rows, len(cols)))
        if cols:
            counts = ", ".join(f'count("{c[1]}")' for c in cols)
            cur.execute(f'SELECT {counts} FROM "{name}"')
            non_null = cur.fetchone()
            for (pos, col, dtype), nn in zip(cols, non_null):
                pct_missing = round(100.0 * (rows - nn) / rows, 1) if rows else None
                columns_profile.append((name, pos, col, dtype, rows, nn, pct_missing))
    except Exception as error:
        notes.append(f"profile {name}: {str(error).strip().splitlines()[0]}")

import csv
with open(OUT / "00_inventory.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["relation", "kind", "rows", "columns"])
    w.writerows(inventory)
with open(OUT / "01_columns.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["relation", "ordinal_position", "column_name", "data_type", "rows", "non_null", "pct_missing"])
    w.writerows(columns_profile)

# 2. season distribution
safe("season distribution", lambda: copy_query_to_csv("""
    SELECT s.season_label, COUNT(*) AS records, COUNT(DISTINCT f.player_key) AS players,
           ROUND(AVG(f.rating), 2) AS avg_rating, SUM(f.goals) AS total_goals,
           SUM(f.assists) AS total_assists, SUM(f.minutes) AS total_minutes
    FROM fact_player_season_stats f JOIN dim_season s ON s.season_key = f.season_key
    GROUP BY s.season_label ORDER BY s.season_label""", OUT / "02_season_distribution.csv"))

# 3. why rows were rejected, with player and league
safe("rejected summary", lambda: copy_query_to_csv(
    "SELECT reason, COUNT(*) AS rows FROM etl_rejected GROUP BY reason ORDER BY rows DESC",
    OUT / "03_rejected_summary.csv"))
safe("rejected detail", lambda: copy_query_to_csv("""
    SELECT reason, record->>'player_name' AS player, record->>'season' AS season,
           record->>'team_name' AS team, record->>'api_team_id' AS api_team_id,
           record->>'league_name' AS league, record->>'api_league_id' AS api_league_id,
           record->>'league_country' AS league_country, record->>'minutes' AS minutes
    FROM etl_rejected ORDER BY reason, player, season""", OUT / "03_rejected_detail.csv"))

# 4. project files that explain how the data was produced
project = OUT / "project_files"
project.mkdir()
wanted = ["data/reference/candidates.csv", "data/reference/discovered_players.csv", "resolution_log.csv", "logs/last_success.txt"]
wanted += [str(p) for p in Path("data/clean").glob("*")] if Path("data/clean").exists() else []
logs = sorted(Path("logs").glob("pipeline_*.log")) if Path("logs").exists() else []
wanted += [str(logs[-1])] if logs else []
for item in wanted:
    src = Path(item)
    if src.exists() and src.is_file():
        shutil.copy(src, project / src.name)

with open(OUT / "README_export.txt", "w", encoding="utf-8") as f:
    f.write(f"9ARTAGI warehouse export\nCreated: {datetime.now().isoformat(timespec='seconds')}\n")
    f.write(f"Server: {server_version}\n\nRelations:\n")
    for name, kind, rows, ncols in inventory:
        f.write(f"  {kind:<5} {name:<32} {rows:>7} rows  {ncols:>3} columns\n")
    f.write("\nProblems during export:\n" + ("\n".join("  " + n for n in notes) if notes else "  none\n"))
    f.write("\nNo password and no API key are included in this export.\n")

zip_name = f"artagi_export_{datetime.now().strftime('%Y%m%d_%H%M')}.zip"
with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(OUT.rglob("*")):
        if path.is_file():
            z.write(path, path.relative_to(OUT))
size_kb = Path(zip_name).stat().st_size / 1024
print(f"\nDone. {zip_name} ({size_kb:,.0f} KB) with {len(inventory)} tables/views.")
print("Upload this ZIP file in the chat. Problems:", "none" if not notes else notes)
conn.close()
