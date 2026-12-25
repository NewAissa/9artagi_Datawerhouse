"""
9ARTAGI Football Intelligence - Step 1c: entity resolution.

Matches players found on Wikidata (discovered_players.csv) to API-Football
player ids, using GET /players/profiles?search=<last name> (1 request each).

Matching rule (FR-04):
  - exact birth date match, single result  -> 'matched'   (added to candidates.csv)
  - several or fuzzy results               -> 'uncertain' (manual review queue)
  - nothing found                          -> 'not_found'
A name alone never proves identity: the birth date decides.

Filters applied before spending any request:
  - born between 2000 and 2007 (older/younger players are out of scope;
    players under 18 are excluded for privacy, NFR-08, and have no 2022-24 data)
  - women's national team entries are excluded (this module follows men's players)

Idempotent and quota-aware: answers are cached in ./data/raw/, finished players are
kept in resolution_log.csv and skipped, and the run stops before the daily limit.
"""

import csv
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE_URL = "https://v3.football.api-sports.io"
MIN_BIRTH_YEAR, MAX_BIRTH_YEAR = 2000, 2007
STOP_BELOW = 5
PAUSE_SECONDS = 6.5
MAX_CALLS = 35   # real API requests per run (cached answers are free); rerun tomorrow for more

# Key from the environment (recommended), or paste it here for a quick test
API_KEY = os.environ.get("API_FOOTBALL_KEY") or "PUT_YOUR_KEY_HERE"
if API_KEY == "PUT_YOUR_KEY_HERE":
    sys.exit("Set your key first:  $env:API_FOOTBALL_KEY='your_key'")
HEADERS = {"x-apisports-key": API_KEY}

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = Path("data/reference/resolution_log.csv")
LOG_FIELDS = ["wikidata_id", "name", "birth_date", "search_term", "status",
              "api_player_id", "api_name", "api_birth_date", "note"]


def strip_accents(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def search_term(name):
    """Last word of the name, letters only, at least 3 characters (API rule)."""
    tokens = [re.sub(r"[^A-Za-z]", "", strip_accents(t)) for t in name.split()]
    tokens = [t for t in tokens if t]
    for t in reversed(tokens):
        if len(t) >= 3:
            return t
    return None


def name_tokens(text):
    return {t.lower() for t in re.findall(r"[A-Za-z]{3,}", strip_accents(text or ""))}


def fetch_profiles(term):
    """One API call (or the cached answer). Returns (data, rate_error)."""
    cached = sorted(RAW_DIR.glob(f"*_players_profiles_search-{term}.json"))
    if cached:
        return json.loads(cached[-1].read_text(encoding="utf-8")), False, cached[-1].name, None
    response = requests.get(BASE_URL + "/players/profiles", headers=HEADERS,
                            params={"search": term}, timeout=30)
    data = response.json()
    errors = data.get("errors")
    if isinstance(errors, dict) and any(k in errors for k in ("rateLimit", "requests")):
        return data, True, None, None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = RAW_DIR / f"{stamp}_players_profiles_search-{term}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    left = response.headers.get("x-ratelimit-requests-remaining")
    return data, False, path.name, int(left) if left and left.isdigit() else None


def decide(wd_name, wd_birth, results):
    """Return (status, chosen_profile_or_None, note)."""
    profiles = [item.get("player", item) for item in results]
    same_birth = [p for p in profiles if (p.get("birth") or {}).get("date") == wd_birth]
    if len(same_birth) == 1:
        return "matched", same_birth[0], "exact birth date"
    if len(same_birth) > 1:
        return "uncertain", same_birth[0], f"{len(same_birth)} profiles share this birth date"
    wanted = name_tokens(wd_name)
    similar = [p for p in profiles if wanted & name_tokens(
        f"{p.get('firstname') or ''} {p.get('lastname') or ''} {p.get('name') or ''}")]
    if similar:
        return "uncertain", similar[0], "similar name but different or missing birth date"
    return "not_found", None, "no profile returned"


# ---- load inputs ----
with open("data/reference/discovered_players.csv", newline="", encoding="utf-8-sig") as f:
    discovered = list(csv.DictReader(f))
with open("data/reference/candidates.csv", newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    cand_fields = reader.fieldnames
    candidates = list(reader)
known_ids = {c["api_player_id"] for c in candidates}

log = []
if LOG_FILE.exists():
    with open(LOG_FILE, newline="", encoding="utf-8-sig") as f:
        log = list(csv.DictReader(f))
done_wd_ids = {r["wikidata_id"] for r in log}

# ---- filter and order the work list ----
todo = []
for p in discovered:
    year = int(p["birth_date"][:4])
    club = p["current_club"] or ""
    if not (MIN_BIRTH_YEAR <= year <= MAX_BIRTH_YEAR) or "women" in club.lower():
        continue
    if p["wikidata_id"] in done_wd_ids:
        continue
    todo.append(p)
todo.sort(key=lambda p: (p["current_club"] == "", p["birth_date"]), reverse=False)  # known club first
print(f"{len(todo)} players to resolve (1 request each, cached answers are free)")

stopped = False
calls_made = 0
for p in todo:
    term = search_term(p["name"])
    if not term:
        log.append({"wikidata_id": p["wikidata_id"], "name": p["name"], "birth_date": p["birth_date"],
                    "search_term": "", "status": "not_found", "api_player_id": "",
                    "api_name": "", "api_birth_date": "", "note": "no usable search term"})
        continue
    data, rate_error, source_file, left = fetch_profiles(term)
    if rate_error:
        print(f"  Limit reached ({data.get('errors')}). Stopping; run again later.")
        stopped = True
        break
    status, prof, note = decide(p["name"], p["birth_date"], data.get("response") or [])
    api_id = prof.get("id") if prof else ""
    log.append({"wikidata_id": p["wikidata_id"], "name": p["name"], "birth_date": p["birth_date"],
                "search_term": term, "status": status, "api_player_id": api_id,
                "api_name": prof.get("name") if prof else "",
                "api_birth_date": (prof.get("birth") or {}).get("date") if prof else "",
                "note": note})
    print(f"  {p['name']:<28} search '{term}' -> {status} {api_id}  (left today: {left})")

    # matched players join the candidate pool, unless already there
    if status == "matched" and str(api_id) not in known_ids:
        row = {k: "" for k in cand_fields}
        row.update({"api_player_id": api_id, "name": p["name"], "age": prof.get("age") or "",
                    "origin": "wikidata_api_profile", "source_file": source_file,
                    "extracted_at": source_file.split("_")[0] if source_file else "",
                    "eligibility_status": "to_verify", "manual_check_done": "no"})
        candidates.append(row)
        known_ids.add(str(api_id))

    if left is not None and left < STOP_BELOW:
        print("  Quota almost used. Stopping safely.")
        stopped = True
        break
    if left is not None:  # a real call was made: respect 10 requests per minute
        calls_made += 1
        if calls_made >= MAX_CALLS:
            print(f"  Reached the cap of {MAX_CALLS} requests for this run. Stopping.")
            stopped = True
            break
        time.sleep(PAUSE_SECONDS)

# ---- save results ----
with open(LOG_FILE, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
    w.writeheader()
    w.writerows(log)
with open("data/reference/candidates.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cand_fields)
    w.writeheader()
    w.writerows(candidates)

counts = {}
for r in log:
    counts[r["status"]] = counts.get(r["status"], 0) + 1
print(f"\nResolution log: {counts} | candidates now: {len(candidates)} players")
print("STOPPED EARLY, run again later." if stopped else "Work list finished.")
print("Review 'uncertain' rows in resolution_log.csv by hand (compare birth dates).")
