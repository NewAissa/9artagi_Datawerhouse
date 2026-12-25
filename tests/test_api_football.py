"""
9ARTAGI Football Intelligence - Step 0: API-Football connection test.

What it does (5 requests in total, out of the 100/day free quota):
  1. GET /status                  -> plan and quota
  2. GET /teams?search=Tunisia    -> finds the Tunisia national team id
  3. GET /players/squads?team=ID  -> gives us a real Tunisian player id
  4. GET /players?id=..&season=2024
  5. GET /players?id=..&season=2026

Every raw response is saved in ./raw/ with a timestamp (immutable raw zone).
The API key is read from an environment variable, never written in the code.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE_URL = "https://v3.football.api-sports.io"
RAW_DIR = Path("raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

API_KEY = os.environ.get("API_FOOTBALL_KEY", "")
if not API_KEY:
    sys.exit("Missing key. Set the API_FOOTBALL_KEY environment variable first.")

HEADERS = {"x-apisports-key": API_KEY}


def call_api(endpoint, params=None):
    """Call one endpoint, save the raw JSON to disk, print quota and errors."""
    params = params or {}
    response = requests.get(BASE_URL + endpoint, headers=HEADERS, params=params, timeout=30)
    data = response.json()

    # Save the raw response exactly as received, with extraction time
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = endpoint.strip("/").replace("/", "_")
    suffix = "_".join(f"{k}-{v}" for k, v in params.items())
    path = RAW_DIR / f"{stamp}_{name}_{suffix}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    remaining = response.headers.get("x-ratelimit-requests-remaining", "?")
    print(f"\n>>> {endpoint} {params}")
    print(f"    HTTP {response.status_code} | requests left today: {remaining}")
    # The API often answers HTTP 200 with the problem described in "errors"
    if data.get("errors"):
        print(f"    ERRORS: {data['errors']}")
    print(f"    results: {data.get('results')} | saved: {path}")
    return data


# 1. Plan and quota
status = call_api("/status")
account = status.get("response", {})
if account:
    print("    plan:", account.get("subscription", {}).get("plan"),
          "| used:", account.get("requests", {}).get("current"),
          "/", account.get("requests", {}).get("limit_day"))

# 2. Tunisia national team id
teams = call_api("/teams", {"search": "Tunisia"})
national = [t["team"] for t in teams.get("response", []) if t["team"].get("national")]
if not national:
    sys.exit("Could not find the Tunisia national team. Check the saved JSON in ./raw/")
team_id = national[0]["id"]
print(f"    Tunisia national team id = {team_id}")

# 3. One real player id from the national squad
squad = call_api("/players/squads", {"team": team_id})
players = squad.get("response", [{}])[0].get("players", [])
if not players:
    sys.exit("No squad returned. Check the saved JSON in ./raw/")
player = players[0]
print(f"    test player: {player['name']} (id {player['id']})")

# 4 and 5. The two season tests
for season in (2024, 2026):
    result = call_api("/players", {"id": player["id"], "season": season})
    if result.get("response"):
        print(f"    OK: season {season} is accessible")
    else:
        print(f"    season {season}: no data (see ERRORS above)")

print("\nDone. Send me the full console output (do NOT include your API key).")
