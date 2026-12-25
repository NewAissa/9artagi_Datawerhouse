"""
9ARTAGI Football Intelligence - Step 3: auditable Pandas cleaning.

Reads immutable API-Football JSON files from data/raw and writes:
  player_season_clean.csv       accepted player x club x competition x season rows
  rejected_records.csv          invalid rows with explicit rejection reasons
  coverage.csv                  one status per player-season source response
  api_response_issues.csv       empty/error responses, retained for audit
  missing_value_ledger.csv      one row per missing field with a reason
  missing_value_profile.csv     field-level missing counts and percentages
  quality_report.txt            human-readable quality summary
  cleaning_manifest.json        run metadata and reconciliation

Missing statistics are NOT imputed to zero. They remain NULL/blank.
"""

import hashlib
import json
import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
SEASONS = [2022, 2023, 2024]
FILE_RE = re.compile(r"^(\d{8}T\d{6}Z)_players_id-(\d+)_season-(\d{4})\.json$")
RUN_ID = str(uuid.uuid4())
STARTED_AT = datetime.now(timezone.utc).isoformat()

STAT_COLUMNS = [
    "appearances", "lineups", "minutes", "rating", "subs_in", "subs_out", "bench",
    "shots_total", "shots_on", "goals", "assists", "goals_conceded", "saves",
    "passes_total", "passes_key", "passes_accuracy", "tackles", "blocks",
    "interceptions", "duels_total", "duels_won", "dribbles_attempts",
    "dribbles_success", "fouls_drawn", "fouls_committed", "yellow", "yellow_red",
    "red", "pen_scored", "pen_missed", "pen_saved"
]
COUNT_COLUMNS = [c for c in STAT_COLUMNS if c not in ("rating", "passes_accuracy")]
GK_ONLY = ["goals_conceded", "saves", "pen_saved"]
PROFILE_COLUMNS = ["birth_date", "height_cm", "weight_kg", "nationality", "firstname", "lastname"]

def nested(data, *keys):
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data

def first_number(value):
    if value is None:
        return None
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None

def age_category(age):
    if age is None or pd.isna(age):
        return "Unknown"
    if age < 17: return "U17"
    if age < 20: return "U20"
    if age < 23: return "U23"
    return "Senior"

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

raw_files = sorted(RAW_DIR.glob("*.json"))
if not raw_files:
    raise SystemExit(f"No JSON files found in {RAW_DIR.resolve()}")

# Keep the latest response per player-season. The raw files remain untouched.
latest = {}
for path in raw_files:
    match = FILE_RE.match(path.name)
    if not match:
        continue
    season = int(match.group(3))
    if season not in SEASONS:
        continue
    key = (int(match.group(2)), season)
    latest[key] = (path, match.group(1))

rows, coverage, api_issues = [], [], []
for (player_id, season), (path, extracted_at) in sorted(latest.items()):
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        coverage.append({
            "api_player_id": player_id, "season": season, "status": "invalid_json",
            "blocks": 0, "source_file": path.name, "error": str(exc)
        })
        api_issues.append({
            "api_player_id": player_id, "season": season, "status": "invalid_json",
            "source_file": path.name, "errors": str(exc)
        })
        continue

    errors = payload.get("errors") or {}
    response = payload.get("response") or []
    if errors:
        status = "api_error"
    elif not response:
        status = "success_empty"
    else:
        status = "success_with_data"

    blocks = len((response[0].get("statistics") or [])) if response else 0
    coverage.append({
        "api_player_id": player_id, "season": season, "status": status,
        "blocks": blocks, "source_file": path.name,
        "extracted_at": extracted_at,
        "error_detail": json.dumps(errors, ensure_ascii=False) if errors else None
    })

    if status in ("api_error", "success_empty", "invalid_json"):
        api_issues.append({
            "api_player_id": player_id, "season": season, "status": status,
            "source_file": path.name,
            "errors": json.dumps(errors, ensure_ascii=False) if errors else None
        })
        continue

    for item in response:
        player = item.get("player") or {}
        for stat in (item.get("statistics") or []):
            rows.append({
                "api_player_id": player.get("id"),
                "player_name": (player.get("name") or "").strip() or None,
                "firstname": player.get("firstname"),
                "lastname": player.get("lastname"),
                "birth_date": nested(player, "birth", "date"),
                "nationality": player.get("nationality"),
                "height_cm": first_number(player.get("height")),
                "weight_kg": first_number(player.get("weight")),
                "api_team_id": nested(stat, "team", "id"),
                "team_name": nested(stat, "team", "name"),
                "api_league_id": nested(stat, "league", "id"),
                "league_name": nested(stat, "league", "name"),
                "league_country": nested(stat, "league", "country"),
                "season": season,
                "position": nested(stat, "games", "position"),
                "appearances": nested(stat, "games", "appearences"),
                "lineups": nested(stat, "games", "lineups"),
                "minutes": nested(stat, "games", "minutes"),
                "rating": nested(stat, "games", "rating"),
                "subs_in": nested(stat, "substitutes", "in"),
                "subs_out": nested(stat, "substitutes", "out"),
                "bench": nested(stat, "substitutes", "bench"),
                "shots_total": nested(stat, "shots", "total"),
                "shots_on": nested(stat, "shots", "on"),
                "goals": nested(stat, "goals", "total"),
                "assists": nested(stat, "goals", "assists"),
                "goals_conceded": nested(stat, "goals", "conceded"),
                "saves": nested(stat, "goals", "saves"),
                "passes_total": nested(stat, "passes", "total"),
                "passes_key": nested(stat, "passes", "key"),
                "passes_accuracy": nested(stat, "passes", "accuracy"),
                "tackles": nested(stat, "tackles", "total"),
                "blocks": nested(stat, "tackles", "blocks"),
                "interceptions": nested(stat, "tackles", "interceptions"),
                "duels_total": nested(stat, "duels", "total"),
                "duels_won": nested(stat, "duels", "won"),
                "dribbles_attempts": nested(stat, "dribbles", "attempts"),
                "dribbles_success": nested(stat, "dribbles", "success"),
                "fouls_drawn": nested(stat, "fouls", "drawn"),
                "fouls_committed": nested(stat, "fouls", "committed"),
                "yellow": nested(stat, "cards", "yellow"),
                "yellow_red": nested(stat, "cards", "yellowred"),
                "red": nested(stat, "cards", "red"),
                "pen_scored": nested(stat, "penalty", "scored"),
                "pen_missed": nested(stat, "penalty", "missed"),
                "pen_saved": nested(stat, "penalty", "saved"),
                "source_file": path.name,
                "extracted_at": extracted_at,
            })

df = pd.DataFrame(rows)
if df.empty:
    raise SystemExit("No statistics blocks were found; see coverage.csv/API issues.")

# Standardize strings and numeric types. Blank strings become missing, never zero.
TEXT_COLUMNS = [
    "player_name", "firstname", "lastname", "birth_date", "nationality",
    "team_name", "league_name", "league_country", "position", "source_file",
    "extracted_at"
]
for col in TEXT_COLUMNS:
    if col in df:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

for col in COUNT_COLUMNS + ["rating", "passes_accuracy", "api_player_id", "api_team_id",
                            "api_league_id", "season", "height_cm", "weight_kg"]:
    if col in df:
        df[col] = pd.to_numeric(df[col], errors="coerce")

df["birth_date"] = pd.to_datetime(df["birth_date"], errors="coerce")
df["rating"] = df["rating"].round(2)
df["position"] = df["position"].replace({"Forward": "Attacker"})

# Position-specific measures: an outfield player's goalkeeper stats are not applicable.
is_goalkeeper = df["position"].eq("Goalkeeper")
for col in GK_ONLY:
    df.loc[~is_goalkeeper, col] = pd.NA

def age_at_season_start(row):
    birth = row["birth_date"]
    if pd.isna(birth):
        return None
    start = date(int(row["season"]), 8, 1)
    b = birth.date()
    return start.year - b.year - ((start.month, start.day) < (b.month, b.day))

df["age_at_season_start"] = df.apply(age_at_season_start, axis=1)
df["age_category"] = df["age_at_season_start"].apply(age_category)

# Rejection rules: reject structurally unusable rows; keep missing optional measures.
rejected_frames = []
active = df.copy()

def reject(mask, reason):
    global active
    bad = active.loc[mask].copy()
    if not bad.empty:
        bad["reject_reason"] = reason
        rejected_frames.append(bad)
        active = active.loc[~mask].copy()

reject(active["api_player_id"].isna(), "missing_player_id")
reject(active["api_team_id"].isna() | active["api_league_id"].isna(),
       "missing_team_or_competition")
reject(active["minutes"].isna() & active["appearances"].isna(),
       "no_playing_data")
reject(active["minutes"].lt(0), "negative_minutes")
reject(active["appearances"].lt(0), "negative_appearances")
reject(active["lineups"].lt(0), "negative_lineups")
reject(active[COUNT_COLUMNS].lt(0).any(axis=1), "negative_statistic")
reject(active["rating"].notna() & ~active["rating"].between(0, 10),
       "rating_out_of_range")
reject(active["passes_accuracy"].notna() & ~active["passes_accuracy"].between(0, 100),
       "passes_accuracy_out_of_range")

# Plausibility issues are flagged rather than silently discarded.
active["quality_flag"] = ""
def add_flag(mask, flag):
    active.loc[mask.fillna(False), "quality_flag"] = active.loc[
        mask.fillna(False), "quality_flag"
    ].apply(lambda old: f"{old};{flag}".strip(";") if old else flag)

add_flag(active["lineups"] > active["appearances"], "lineups_gt_appearances")
add_flag(active["shots_on"] > active["shots_total"], "shots_on_gt_shots_total")
add_flag(active["duels_won"] > active["duels_total"], "duels_won_gt_duels_total")
add_flag(active["dribbles_success"] > active["dribbles_attempts"],
         "dribbles_success_gt_attempts")
add_flag((active["minutes"] > 0) & (active["appearances"] == 0),
         "minutes_without_appearances")

# Duplicate fact grain is rejected and retained with reason.
duplicate_mask = active.duplicated(
    ["api_player_id", "api_team_id", "api_league_id", "season"], keep="first"
)
reject(duplicate_mask, "duplicate_player_club_competition_season")

rejected = (pd.concat(rejected_frames, ignore_index=True)
            if rejected_frames else pd.DataFrame(columns=list(active.columns)+["reject_reason"]))

# Missingness ledger: missing values are classified, never imputed.
ledger_rows = []
dataset_rows = len(active)
for _, row in active.iterrows():
    record_key = "|".join(str(row.get(c, "")) for c in
                          ["api_player_id", "api_team_id", "api_league_id", "season"])
    for col in active.columns:
        if pd.isna(row[col]):
            if col in GK_ONLY and row.get("position") != "Goalkeeper":
                reason = "NOT_APPLICABLE"
            elif col in STAT_COLUMNS:
                reason = "SOURCE_NOT_REPORTED"
            elif col in PROFILE_COLUMNS or col in ("age_at_season_start",):
                reason = "UNKNOWN_MISSING"
            else:
                reason = "UNKNOWN_MISSING"
            ledger_rows.append({
                "run_id": RUN_ID, "dataset": "player_season",
                "record_key": record_key, "source_file": row.get("source_file"),
                "field_name": col, "missing_reason": reason,
                "detected_at": STARTED_AT
            })

missing_ledger = pd.DataFrame(ledger_rows, columns=[
    "run_id", "dataset", "record_key", "source_file", "field_name",
    "missing_reason", "detected_at"
])
if missing_ledger.empty:
    missing_profile = pd.DataFrame(columns=[
        "dataset", "field_name", "missing_reason", "missing_count",
        "total_records", "missing_percentage"
    ])
else:
    missing_profile = (missing_ledger.groupby(
        ["dataset", "field_name", "missing_reason"], dropna=False
    ).size().rename("missing_count").reset_index())
    missing_profile["total_records"] = dataset_rows
    missing_profile["missing_percentage"] = (
        missing_profile["missing_count"] / max(dataset_rows, 1) * 100
    ).round(2)

# Reconciliation uses the flattened statistic rows before validation.
input_rows = len(df)
assert input_rows == len(active) + len(rejected), (
    f"Reconciliation failed: input={input_rows}, accepted={len(active)}, rejected={len(rejected)}"
)

# Export reproducible artifacts.
active.to_csv(CLEAN_DIR / "player_season_clean.csv", index=False, encoding="utf-8-sig")
rejected.to_csv(CLEAN_DIR / "rejected_records.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(coverage).to_csv(CLEAN_DIR / "coverage.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(api_issues).to_csv(CLEAN_DIR / "api_response_issues.csv", index=False, encoding="utf-8-sig")
missing_ledger.to_csv(CLEAN_DIR / "missing_value_ledger.csv", index=False, encoding="utf-8-sig")
missing_profile.to_csv(CLEAN_DIR / "missing_value_profile.csv", index=False, encoding="utf-8-sig")

quality = pd.DataFrame({
    "field_name": active.columns,
    "total_records": len(active),
    "missing_count": [int(active[c].isna().sum()) for c in active.columns],
    "missing_percentage": [(active[c].isna().mean()*100).round(2) for c in active.columns],
    "data_type": [str(active[c].dtype) for c in active.columns]
})
quality.to_csv(CLEAN_DIR / "post_cleaning_quality.csv", index=False, encoding="utf-8-sig")

status_counts = pd.Series([x["status"] for x in coverage]).value_counts().to_dict()
lines = [
    "9ARTAGI POST-CLEANING QUALITY REPORT",
    f"run_id: {RUN_ID}",
    f"started_at_utc: {STARTED_AT}",
    f"raw_json_files: {len(raw_files)}",
    f"player_season_responses: {len(coverage)}",
    f"statistic_rows_before_validation: {input_rows}",
    f"accepted_rows: {len(active)}",
    f"rejected_rows: {len(rejected)}",
    f"missing_value_ledger_rows: {len(missing_ledger)}",
    "",
    "Response status counts:"
]
lines += [f"  {k}: {v}" for k, v in sorted(status_counts.items())]
lines += ["", "Rejected reasons:"]
if len(rejected):
    lines += [f"  {k}: {v}" for k, v in rejected["reject_reason"].value_counts().items()]
else:
    lines.append("  none")
lines += ["", "Top missing fields:"]
lines += [
    f"  {r.field_name} [{r.missing_reason}]: {r.missing_count}/{r.total_records} ({r.missing_percentage:.2f}%)"
    for r in missing_profile.sort_values("missing_percentage", ascending=False).head(25).itertuples()
]
(CLEAN_DIR / "quality_report.txt").write_text("\n".join(lines), encoding="utf-8")

manifest = {
    "project": "9ARTAGI Football Intelligence",
    "run_id": RUN_ID,
    "started_at_utc": STARTED_AT,
    "completed_at_utc": datetime.now(timezone.utc).isoformat(),
    "raw_json_files": len(raw_files),
    "raw_file_sha256": {p.name: sha256(p) for p in raw_files},
    "player_season_responses": len(coverage),
    "response_status_counts": {k: int(v) for k, v in status_counts.items()},
    "statistics_input_rows": input_rows,
    "accepted_rows": len(active),
    "rejected_rows": len(rejected),
    "missing_value_ledger_rows": len(missing_ledger),
    "reconciliation_passed": input_rows == len(active) + len(rejected),
    "missing_value_policy": {
        "imputation": "none for performance measures",
        "source_not_reported": "retained as NULL",
        "not_applicable": "position-specific measures only",
        "unknown_missing": "retained as NULL and documented"
    }
}
(CLEAN_DIR / "cleaning_manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
)

print("\n".join(lines[:15]))
print("\nCleaning complete. Outputs:", CLEAN_DIR.resolve())
