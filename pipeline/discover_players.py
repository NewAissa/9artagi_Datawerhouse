"""
9ARTAGI Football Intelligence - Step 1b: discover more Tunisian players.

Source: Wikidata (open data, queried with SPARQL). One single request finds
footballers with Tunisian citizenship (or playing for Tunisia) born in 2000
or later, with their birth date and current club when Wikidata knows it.

Why this source: no API lists "all Tunisian players worldwide". Wikidata gives
identity data we can then match to API-Football ids (entity resolution, FR-04).

The raw answer is saved untouched in ./data/raw/. Output: discovered_players.csv.
Nationality is NOT proof of FIFA eligibility, so every row stays 'to_verify'.
"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ENDPOINT = "https://query.wikidata.org/sparql"
# Wikimedia asks every client to identify itself with a descriptive User-Agent
HEADERS = {"User-Agent": "9ARTAGI-DWH-student-project/1.0 (university course project)"}
MIN_BIRTH_YEAR = 2000

QUERY = f"""
SELECT ?p ?pLabel ?birth ?clubLabel WHERE {{
  ?p wdt:P106 wd:Q937857 .                               # occupation: association football player
  {{ ?p wdt:P27 wd:Q948 }} UNION {{ ?p wdt:P1532 wd:Q948 }}   # citizen of / plays for Tunisia
  ?p wdt:P569 ?birth .
  FILTER(?birth >= "{MIN_BIRTH_YEAR}-01-01T00:00:00Z"^^xsd:dateTime)
  OPTIONAL {{
    ?p p:P54 ?st . ?st ps:P54 ?club .
    FILTER NOT EXISTS {{ ?st pq:P582 ?end }}             # no end date = current club
  }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,fr,ar". }}
}}
LIMIT 3000
"""

Path("data/raw").mkdir(parents=True, exist_ok=True)
response = requests.get(ENDPOINT, params={"query": QUERY, "format": "json"},
                        headers=HEADERS, timeout=90)
response.raise_for_status()
data = response.json()

# Save the raw answer exactly as received (immutable raw zone)
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
raw_path = Path("data/raw") / f"{stamp}_wikidata_tunisian_footballers.json"
raw_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

# One player can appear several times (several current clubs): group by Wikidata id
players = {}
for row in data["results"]["bindings"]:
    qid = row["p"]["value"].rsplit("/", 1)[-1]
    name = row.get("pLabel", {}).get("value")
    birth = row["birth"]["value"][:10]
    club = row.get("clubLabel", {}).get("value")
    entry = players.setdefault(qid, {"wikidata_id": qid, "name": name,
                                     "birth_date": birth, "clubs": set()})
    if club:
        entry["clubs"].add(club)

# Skip entries whose label is just the Q-number (no readable name)
rows = [p for p in players.values() if p["name"] and not p["name"].startswith("Q")]
rows.sort(key=lambda p: p["birth_date"], reverse=True)  # youngest first = U23 priority

with open("data/reference/discovered_players.csv", "w", newline="", encoding="utf-8-sig") as f:
    fields = ["wikidata_id", "name", "birth_date", "current_club", "origin",
              "source_file", "extracted_at", "eligibility_status", "manual_check_done"]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for p in rows:
        writer.writerow({
            "wikidata_id": p["wikidata_id"], "name": p["name"],
            "birth_date": p["birth_date"],
            "current_club": " | ".join(sorted(p["clubs"])) or "",   # empty = unknown
            "origin": "wikidata", "source_file": raw_path.name, "extracted_at": stamp,
            "eligibility_status": "to_verify", "manual_check_done": "no",
        })

print(f"{len(rows)} players written to discovered_players.csv")
with_club = sum(1 for p in rows if p["clubs"])
print(f"  with a known current club: {with_club} | without: {len(rows) - with_club}")
for p in rows[:15]:
    print(f"  {p['birth_date']}  {p['name']:<28} {' | '.join(sorted(p['clubs']))}")
