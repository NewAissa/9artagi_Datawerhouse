"""
9ARTAGI Football Intelligence - Step 2: extract player-season statistics.

For every player in candidates.csv and every season 2022-2024, call
GET /players?id=..&season=.. and save the raw JSON in ./data/raw/.

Design rules (from the requirements):
  - Raw files are never modified (immutable raw zone, FR-02).
  - Idempotent: a player-season already saved is skipped, so running the
    script twice costs no extra request (NFR-03).
  - Quota-aware: stops before the free daily limit is reached and can be
    resumed tomorrow (NFR-04). Free plan = 100 requests/day, 10 per minute.
  - Empty answers are saved too, so we never ask the same thing twice.
"""

import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE_URL = "https://v3.football.api-sports.io"
SEASONS = [2022, 2023, 2024]     # the only seasons the free plan allows
STOP_BELOW = 5                   # keep a few requests as a safety margin
PAUSE_SECONDS = 6.5              # 10 requests per minute maximum

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Same rule as before: key from environment variable if present,
# otherwise paste it below for a quick test (remove it before submitting!).
API_KEY = os.environ.get("API_FOOTBALL_KEY", "")
HEADERS = {"x-apisports-key": API_KEY}


def already_saved(player_id, season):
    """True if a raw file for this player and season exists (even an empty one)."""
    pattern = f"*_players_id-{player_id}_season-{season}.json"
    return any(RAW_DIR.glob(pattern))


def fetch(player_id, season):
    """Call the API once, save the raw answer, return (data, requests_left)."""
    params = {"id": player_id, "season": season}
    response = requests.get(BASE_URL + "/players", headers=HEADERS, params=params, timeout=30)
    data = response.json()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = RAW_DIR / f"{stamp}_players_id-{player_id}_season-{season}.json"

    # Do not save an answer that is only a rate-limit error: it contains no data
    # and would wrongly make the script think this player-season is done.
    errors = data.get("errors")
    is_rate_error = isinstance(errors, dict) and any(k in errors for k in ("rateLimit", "requests"))
    if not is_rate_error:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    left = response.headers.get("x-ratelimit-requests-remaining")
    left = int(left) if left and left.isdigit() else None
    return data, left, errors, is_rate_error


# Read the candidate list built in step 1
with open("data/reference/candidates.csv", newline="", encoding="utf-8-sig") as f:
    candidates = list(csv.DictReader(f))

todo = [(c["api_player_id"], c["name"], s)
        for c in candidates for s in SEASONS
        if not already_saved(c["api_player_id"], s)]
print(f"{len(candidates)} players x {len(SEASONS)} seasons -> {len(todo)} requests still needed")

if todo and not API_KEY:
    print("PARTIAL: API_FOOTBALL_KEY is not configured; no new player-season requests were made.")
    sys.exit(2)

done, empty, stopped = 0, 0, False
for player_id, name, season in todo:
    data, left, errors, is_rate_error = fetch(player_id, season)

    if is_rate_error:
        print(f"  Limit reached ({errors}). Stopping. Run again later (tomorrow 00:00 UTC for the daily limit).")
        stopped = True
        break
    if errors:
        print(f"  {name} {season}: ERRORS {errors}")

    n = data.get("results", 0)
    done += 1
    if n == 0:
        empty += 1
    print(f"  [{done}/{len(todo)}] {name:<22} {season}: {n} result(s) | left today: {left}")

    if left is not None and left < STOP_BELOW:
        print("  Quota almost used. Stopping safely. Run again tomorrow to continue.")
        stopped = True
        break
    time.sleep(PAUSE_SECONDS)

print(f"\nFinished: {done} request(s) made, {empty} empty answer(s), "
      f"{'STOPPED EARLY, run again later' if stopped else 'all player-seasons saved'}.")
