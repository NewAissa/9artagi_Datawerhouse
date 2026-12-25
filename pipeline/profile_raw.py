"""9ARTAGI raw-data profiling and immutable-source inventory."""
import hashlib, json, re, uuid
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/profiling")
OUT_DIR.mkdir(parents=True, exist_ok=True)
RUN_ID = str(uuid.uuid4())
STARTED = datetime.now(timezone.utc).isoformat()
PLAYER_SEASON = re.compile(r"^(\d{8}T\d{6}Z)_players_id-(\d+)_season-(\d{4})\.json$")

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

rows = []
for path in sorted(RAW_DIR.glob("*.json")):
    item = {"file_name": path.name, "relative_path": str(path),
            "size_bytes": path.stat().st_size, "sha256": sha256(path),
            "source_type": "wikidata" if "wikidata" in path.name.lower() else "api_or_other",
            "status": "unclassified", "endpoint": None, "results": None, "errors": None}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            item["status"] = "invalid_structure"
        else:
            item["endpoint"] = payload.get("get")
            item["results"] = payload.get("results")
            errors = payload.get("errors") or {}
            if errors:
                item["status"] = "api_error"
                item["errors"] = json.dumps(errors, ensure_ascii=False)
            elif PLAYER_SEASON.match(path.name) and not payload.get("response"):
                item["status"] = "success_empty"
            elif PLAYER_SEASON.match(path.name):
                item["status"] = "success_with_data"
            else:
                item["status"] = "valid_other"
    except Exception as exc:
        item["status"] = "invalid_json"
        item["errors"] = str(exc)
    rows.append(item)

inventory = pd.DataFrame(rows)
inventory.to_csv(OUT_DIR / "raw_inventory.csv", index=False, encoding="utf-8-sig")
manifest = {
    "project": "9ARTAGI Football Intelligence",
    "run_id": RUN_ID,
    "started_at_utc": STARTED,
    "raw_directory": str(RAW_DIR.resolve()),
    "files_profiled": len(inventory),
    "status_counts": inventory["status"].value_counts().to_dict() if not inventory.empty else {},
    "raw_files_modified": False
}
(OUT_DIR / "profiling_manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(inventory["status"].value_counts().to_string())
print(f"\nProfiled {len(inventory)} immutable raw files. Run ID: {RUN_ID}")
