"""
9ARTAGI Football Intelligence - Step 1: build the candidate pool.

Reads the raw squad file already saved in ./data/raw/ (no API request used)
and writes candidates.csv, the starting list of players to follow.

Each row keeps its source and extraction time (traceability, NFR-02).
Unknown values stay empty (NULL later), never replaced by zero (NFR-01).
Eligibility is NOT assumed: it stays 'to_verify' until checked manually.
"""

import csv
import json
from pathlib import Path

RAW_DIR = Path("data/raw")
OUTPUT = Path("data/reference/candidates.csv")

# Take the most recent saved squad file (timestamp is at the start of the name)
squad_files = sorted(RAW_DIR.glob("*_players_squads_team-28.json"))
if not squad_files:
    raise SystemExit("No squad file found in ./data/raw/. Run test_api_football.py first.")
squad_file = squad_files[-1]
extracted_at = squad_file.name.split("_")[0]  # e.g. 20261217T120047Z

data = json.loads(squad_file.read_text(encoding="utf-8"))
players = data["response"][0]["players"]

rows = []
for p in players:
    rows.append({
        "api_player_id": p.get("id"),
        "name": p.get("name"),
        "age": p.get("age"),            # may be None: kept empty
        "position": p.get("position"),  # API gives Goalkeeper/Defender/Midfielder/Attacker
        "shirt_number": p.get("number"),
        "origin": "national_squad_api_football",
        "source_file": squad_file.name,
        "extracted_at": extracted_at,
        "eligibility_status": "to_verify",
        "manual_check_done": "no",
    })

fields = list(rows[0].keys()) if rows else []
with OUTPUT.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: opens well in Excel
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"{len(rows)} players written to {OUTPUT}")
for r in rows[:10]:
    print(f"  {r['api_player_id']:>7}  {r['name']:<25} {r['position']}  age={r['age']}")
if len(rows) > 10:
    print(f"  ... and {len(rows) - 10} more")
