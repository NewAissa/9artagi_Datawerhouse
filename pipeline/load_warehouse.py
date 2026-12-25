
"""
9ARTAGI Football Intelligence - Step 4: load the warehouse with pygramETL.

Reads:
    data/clean/player_season_clean.csv
    data/clean/rejected_records.csv
    data/clean/missing_value_ledger.csv

Loads PostgreSQL:
    Dimensions:
        dim_player
        dim_club
        dim_competition
        dim_season
        dim_position
        dim_age_category
        dim_source

    Facts:
        fact_player_season_stats

Fact grain:
    player x club x competition x season

Initial and incremental loading:
    - New records are inserted.
    - Records with changed statistical values are updated.
    - Identical records remain unchanged.
    - Missing lineage fields are repaired independently.
    - Duplicate fact records are prevented by the database unique constraint.

Traceability:
    - Every load receives an ETL run ID.
    - Rejected records are retained as historical evidence.
    - Missing values are recorded in etl_missing_value.
    - ETL execution is recorded in etl_audit.

Credentials come from environment variables:
    PG_PASSWORD (required)
    PG_HOST=localhost
    PG_PORT=5432
    PG_DB=artagi_dw
    PG_USER=postgres
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import psycopg2
import pygrametl
from pygrametl.tables import CachedDimension, FactTable


# ============================================================
# 1. CONFIGURATION
# ============================================================

CLEAN_FILE = Path("data/clean/player_season_clean.csv")
REJECT_FILE = Path("data/clean/rejected_records.csv")
MISSING_FILE = Path("data/clean/missing_value_ledger.csv")


INT_MEASURES = [
    "appearances",
    "lineups",
    "minutes",
    "subs_in",
    "subs_out",
    "bench",
    "shots_total",
    "shots_on",
    "goals",
    "assists",
    "goals_conceded",
    "saves",
    "passes_total",
    "passes_key",
    "tackles",
    "blocks",
    "interceptions",
    "duels_total",
    "duels_won",
    "dribbles_attempts",
    "dribbles_success",
    "fouls_drawn",
    "fouls_committed",
    "yellow",
    "yellow_red",
    "red",
    "pen_scored",
    "pen_missed",
    "pen_saved",
]

FLOAT_MEASURES = [
    "rating",
    "passes_accuracy",
]


# Statistical and dimensional attributes used to detect changes.
COMPARE_COLS = INT_MEASURES + FLOAT_MEASURES + [
    "position_key",
    "age_category_key",
    "source_key",
    "age_at_season_start",
    "quality_flag",
]


# Natural grain of the fact table.
GRAIN = [
    "player_key",
    "club_key",
    "competition_key",
    "season_key",
]


# All attributes managed by the pygramETL FactTable.
ALL_MEASURES = COMPARE_COLS + [
    "extracted_at",
    "source_file",
    "etl_run_id",
]


# ============================================================
# 2. DATA CONVERSION HELPERS
# ============================================================

def val(value):
    """
    Convert Pandas/NumPy missing values to Python None.
    Convert NumPy scalar values to native Python values.
    """
    if value is None:
        return None

    if not isinstance(value, str) and pd.isna(value):
        return None

    return value.item() if hasattr(value, "item") else value


def to_int(value):
    value = val(value)
    return None if value is None else int(value)


def to_float(value):
    value = val(value)
    return None if value is None else float(value)


def to_text(value):
    value = val(value)
    return None if value in (None, "") else str(value)


def to_timestamp(value):
    """
    Accept:
        20261222T120000Z
        ISO-8601 timestamps
    """
    value = to_text(value)

    if value is None:
        return None

    try:
        return datetime.strptime(
            value,
            "%Y%m%dT%H%M%SZ"
        ).replace(tzinfo=timezone.utc)

    except ValueError:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        return (
            parsed
            if parsed.tzinfo
            else parsed.replace(tzinfo=timezone.utc)
        )


def same(value_a, value_b):
    """
    Compare values while handling NULL and floating-point precision.
    """
    if value_a is None or value_b is None:
        return value_a is None and value_b is None

    try:
        return abs(float(value_a) - float(value_b)) < 1e-9

    except (TypeError, ValueError):
        return value_a == value_b


# ============================================================
# 3. VALIDATE INPUT FILES
# ============================================================

if not CLEAN_FILE.exists():
    sys.exit(f"Clean input file not found: {CLEAN_FILE}")

if not REJECT_FILE.exists():
    print(f"Warning: rejected records file not found: {REJECT_FILE}")

if not MISSING_FILE.exists():
    print(f"Warning: missing-value ledger not found: {MISSING_FILE}")


df = pd.read_csv(
    CLEAN_FILE,
    encoding="utf-8-sig"
)

rej = (
    pd.read_csv(REJECT_FILE, encoding="utf-8-sig")
    if REJECT_FILE.exists()
    else pd.DataFrame()
)

missing = (
    pd.read_csv(MISSING_FILE, encoding="utf-8-sig")
    if MISSING_FILE.exists()
    else pd.DataFrame()
)


# Validate essential clean dataset columns.
required_columns = [
    "api_player_id",
    "player_name",
    "api_team_id",
    "team_name",
    "api_league_id",
    "league_name",
    "season",
    "position",
    "age_at_season_start",
    "age_category",
    "quality_flag",
    "extracted_at",
    "source_file",
] + ["photo_url", "logo_url"] + INT_MEASURES + FLOAT_MEASURES

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    sys.exit(
        "Missing required columns in clean dataset: "
        + ", ".join(missing_columns)
    )


print("=" * 65)
print("9ARTAGI - PYGRAMETL DATA WAREHOUSE LOADER")
print("=" * 65)

print(f"Accepted records: {len(df)}")
print(f"Rejected records: {len(rej)}")
print(f"Missing-value entries: {len(missing)}")


# ============================================================
# 4. POSTGRESQL CONNECTION
# ============================================================

password = os.environ.get("PG_PASSWORD")

if not password:
    sys.exit(
        "Set your PostgreSQL password first using "
        "$env:PG_PASSWORD"
    )


conn = psycopg2.connect(
    host=os.environ.get("PG_HOST", "localhost"),
    port=os.environ.get("PG_PORT", "5432"),
    dbname=os.environ.get("PG_DB", "artagi_dw"),
    user=os.environ.get("PG_USER", "postgres"),
    password=password,
)

# pygramETL connection wrapper.
dw = pygrametl.ConnectionWrapper(
    connection=conn
)

# Native cursor used for audit and controlled SQL updates.
cur = conn.cursor()


# ============================================================
# 5. CREATE ETL AUDIT RUN
# ============================================================

cur.execute(
    """
    INSERT INTO etl_audit
        (step, status, rows_read)
    VALUES
        (%s, 'running', %s)
    RETURNING run_id
    """,
    (
        "load_player_season_stats",
        len(df),
    )
)

run_id = cur.fetchone()[0]

conn.commit()

print(f"\nETL run ID: {run_id}")
print("ETL status: RUNNING")


# ============================================================
# 6. PYGRAMETL DIMENSION OBJECTS
# ============================================================

player_dim = CachedDimension(
    name="dim_player",
    key="player_key",
    attributes=[
        "api_player_id",
        "player_name",
        "firstname",
        "lastname",
        "birth_date",
        "nationality",
        "height_cm",
        "weight_kg",
        "photo_url",
    ],
    lookupatts=["api_player_id"],
)


club_dim = CachedDimension(
    name="dim_club",
    key="club_key",
    attributes=[
        "api_team_id",
        "club_name",
        "logo_url",
    ],
    lookupatts=["api_team_id"],
)


competition_dim = CachedDimension(
    name="dim_competition",
    key="competition_key",
    attributes=[
        "api_league_id",
        "competition_name",
        "country",
    ],
    lookupatts=["api_league_id"],
)


season_dim = CachedDimension(
    name="dim_season",
    key="season_key",
    attributes=[
        "season_year",
        "season_label",
    ],
    lookupatts=["season_year"],
)


position_dim = CachedDimension(
    name="dim_position",
    key="position_key",
    attributes=[
        "position_name",
    ],
    lookupatts=["position_name"],
)


age_dim = CachedDimension(
    name="dim_age_category",
    key="age_category_key",
    attributes=[
        "category_name",
        "min_age",
        "max_age",
    ],
    lookupatts=["category_name"],
)


source_dim = CachedDimension(
    name="dim_source",
    key="source_key",
    attributes=[
        "source_name",
        "source_type",
    ],
    lookupatts=["source_name"],
)


# ============================================================
# 7. PYGRAMETL FACT OBJECT
# ============================================================

fact = FactTable(
    name="fact_player_season_stats",
    keyrefs=GRAIN,
    measures=ALL_MEASURES,
)


# ============================================================
# 8. ETL COUNTERS
# ============================================================

inserted = 0
updated = 0
unchanged = 0
lineage_updated = 0

rejected_stored = 0
missing_logged = 0


# ============================================================
# 9. EXTRACTION AND LOADING
# ============================================================

try:

    # --------------------------------------------------------
    # 9.1 Ensure source dimension
    # --------------------------------------------------------

    source_key = source_dim.ensure({
        "source_name": "api_football",
        "source_type": "api",
    })

    unknown_age_key = age_dim.lookup({
        "category_name": "Unknown"
    })


    # --------------------------------------------------------
    # 9.2 Process accepted player-season records
    # --------------------------------------------------------

    for _, r in df.iterrows():

        year = int(r["season"])

        # PLAYER DIMENSION
        player_key = player_dim.ensure({
            "api_player_id": int(r["api_player_id"]),
            "player_name": (
                to_text(r["player_name"]) or "Unknown"
            ),
            "firstname": to_text(r.get("firstname")),
            "lastname": to_text(r.get("lastname")),
            "birth_date": to_text(r.get("birth_date")),
            "nationality": to_text(r.get("nationality")),
            "height_cm": to_int(r.get("height_cm")),
            "weight_kg": to_int(r.get("weight_kg")),
            "photo_url": to_text(r.get("photo_url")),
        })


        # Update existing dimension records too.
        if to_text(r.get("photo_url")):
            cur.execute(
                """
                UPDATE dim_player
                SET photo_url = %s
                WHERE player_key = %s
                AND photo_url IS DISTINCT FROM %s
                """,
                (
                    to_text(r.get("photo_url")),
                    player_key,
                    to_text(r.get("photo_url")),
                )
            )

        # CLUB DIMENSION
        club_key = club_dim.ensure({
            "api_team_id": int(r["api_team_id"]),
            "club_name": (
                to_text(r["team_name"]) or "Unknown"
            ),
            "logo_url": to_text(r.get("logo_url")),
        })
        # Update existing dimension records too.
        if to_text(r.get("logo_url")):
            cur.execute(
                """
                UPDATE dim_club
                SET logo_url = %s
                WHERE club_key = %s
                AND logo_url IS DISTINCT FROM %s
                """,
                (
                    to_text(r.get("logo_url")),
                    club_key,
                    to_text(r.get("logo_url")),
                )
            )

        # COMPETITION DIMENSION
        competition_key = competition_dim.ensure({
            "api_league_id": int(r["api_league_id"]),
            "competition_name": (
                to_text(r["league_name"]) or "Unknown"
            ),
            "country": to_text(r.get("league_country")),
        })


        # SEASON DIMENSION
        season_key = season_dim.ensure({
            "season_year": year,
            "season_label": f"{year}/{str(year + 1)[-2:]}",
        })


        # POSITION DIMENSION
        position_key = position_dim.ensure({
            "position_name": (
                to_text(r["position"]) or "Unknown"
            ),
        })


        # AGE CATEGORY DIMENSION
        age_key = age_dim.lookup({
            "category_name": (
                to_text(r["age_category"]) or "Unknown"
            ),
        })

        if age_key is None:
            age_key = unknown_age_key

        if age_key is None:
            raise ValueError(
                "Unknown age category is missing from dim_age_category"
            )


        # ----------------------------------------------------
        # 9.3 Construct fact record
        # ----------------------------------------------------

        row = {
            "player_key": player_key,
            "club_key": club_key,
            "competition_key": competition_key,
            "season_key": season_key,

            "position_key": position_key,
            "age_category_key": age_key,
            "source_key": source_key,

            "age_at_season_start": to_int(
                r["age_at_season_start"]
            ),

            "quality_flag": to_text(
                r["quality_flag"]
            ),

            "extracted_at": to_timestamp(
                r["extracted_at"]
            ),

            "source_file": to_text(
                r["source_file"]
            ),

            "etl_run_id": run_id,
        }


        # Integer measures
        for measure in INT_MEASURES:
            row[measure] = to_int(r[measure])


        # Floating-point measures
        for measure in FLOAT_MEASURES:
            row[measure] = to_float(r[measure])


        # ----------------------------------------------------
        # 9.4 Find existing fact by natural grain
        # ----------------------------------------------------

        existing = fact.lookup(row)


        # CASE A: New fact record
        if existing is None:

            fact.insert(row)

            inserted += 1


        # CASE B: Statistical or dimensional values changed
        elif any(
            not same(existing[column], row[column])
            for column in COMPARE_COLS
        ):

            update_columns = COMPARE_COLS + [
                "extracted_at",
                "source_file",
                "etl_run_id",
            ]

            cur.execute(
                """
                UPDATE fact_player_season_stats
                SET
                """
                + ", ".join(
                    f"{column} = %s"
                    for column in update_columns
                )
                + """
                WHERE
                    player_key = %s
                    AND club_key = %s
                    AND competition_key = %s
                    AND season_key = %s
                """,
                (
                    [row[column] for column in update_columns]
                    + [row[key] for key in GRAIN]
                ),
            )

            updated += 1


        # CASE C: Statistical values unchanged
        else:

            # Repair missing lineage only.
            # Existing statistical measures are not modified.
            cur.execute(
                """
                UPDATE fact_player_season_stats
                SET
                    source_file = COALESCE(source_file, %s),
                    etl_run_id = COALESCE(etl_run_id, %s)
                WHERE
                    player_key = %s
                    AND club_key = %s
                    AND competition_key = %s
                    AND season_key = %s
                    AND (
                        (
                            source_file IS NULL
                            AND %s IS NOT NULL
                        )
                        OR
                        (
                            etl_run_id IS NULL
                            AND %s IS NOT NULL
                        )
                    )
                """,
                (
                    row["source_file"],
                    row["etl_run_id"],

                    row["player_key"],
                    row["club_key"],
                    row["competition_key"],
                    row["season_key"],

                    row["source_file"],
                    row["etl_run_id"],
                ),
            )

            if cur.rowcount > 0:
                lineage_updated += 1
            else:
                unchanged += 1


    # ========================================================
    # 10. STORE REJECTED RECORDS
    # ========================================================

    # Historical rejection evidence is retained.
    # Each execution stores its own run-specific records.

    for _, r in rej.iterrows():

        cur.execute(
            """
            INSERT INTO etl_rejected
                (run_id, source_file, reason, record)
            VALUES
                (%s, %s, %s, %s::jsonb)
            """,
            (
                run_id,
                to_text(r.get("source_file")),
                to_text(r.get("reject_reason")) or "unknown",

                json.dumps(
                    r.dropna().to_dict(),
                    default=str,
                    ensure_ascii=False,
                ),
            ),
        )

        rejected_stored += 1


    # ========================================================
    # 11. STORE FIELD-LEVEL MISSINGNESS
    # ========================================================

    # Every missing-value entry is linked to this PostgreSQL
    # ETL execution, rather than reusing a previous CSV run ID.

    if not missing.empty:

        for _, r in missing.iterrows():

            cur.execute(
                """
                INSERT INTO etl_missing_value
                (
                    run_id,
                    dataset,
                    record_key,
                    source_file,
                    field_name,
                    missing_reason,
                    detected_at
                )
                VALUES
                    (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    run_id,

                    to_text(r.get("dataset"))
                    or "player_season",

                    to_text(r.get("record_key")),

                    to_text(r.get("source_file")),

                    to_text(r.get("field_name")),

                    to_text(r.get("missing_reason"))
                    or "UNKNOWN_MISSING",

                    (
                        to_timestamp(r.get("detected_at"))
                        if to_text(r.get("detected_at"))
                        else None
                    ),
                ),
            )

            missing_logged += 1


    # ========================================================
    # 12. COMMIT WAREHOUSE DATA
    # ========================================================

    dw.commit()


    # ========================================================
    # 13. UPDATE ETL AUDIT
    # ========================================================

    audit_message = (
        f"inserted={inserted}, "
        f"updated={updated}, "
        f"lineage_updated={lineage_updated}, "
        f"unchanged={unchanged}, "
        f"rejected_stored={rejected_stored}, "
        f"missing_fields_logged={missing_logged}"
    )


    cur.execute(
        """
        UPDATE etl_audit
        SET
            finished_at = now(),
            rows_read = %s,
            rows_loaded = %s,
            rows_rejected = %s,
            status = 'success',
            message = %s
        WHERE run_id = %s
        """,
        (
            len(df) + len(rej),

            inserted + updated + lineage_updated,

            len(rej),

            audit_message,

            run_id,
        ),
    )

    conn.commit()


# ============================================================
# 14. ERROR HANDLING
# ============================================================

except Exception as error:

    conn.rollback()

    cur.execute(
        """
        UPDATE etl_audit
        SET
            finished_at = now(),
            rows_read = %s,
            rows_rejected = %s,
            status = 'failed',
            message = %s
        WHERE run_id = %s
        """,
        (
            len(df) + len(rej),
            len(rej),
            str(error)[:500],
            run_id,
        ),
    )

    conn.commit()

    raise


# ============================================================
# 15. EXECUTION SUMMARY
# ============================================================

print("\n" + "=" * 65)
print("9ARTAGI ETL EXECUTION SUMMARY")
print("=" * 65)

print(f"ETL run ID:          {run_id}")
print("ETL status:          SUCCESS")

print(f"Inserted:            {inserted}")
print(f"Statistically updated: {updated}")
print(f"Lineage repaired:    {lineage_updated}")
print(f"Unchanged:           {unchanged}")

print(f"Rejected stored:     {rejected_stored}")
print(f"Missing fields logged: {missing_logged}")

print("-" * 65)


# ============================================================
# 16. DATABASE TABLE COUNTS
# ============================================================

tables = [
    "dim_player",
    "dim_club",
    "dim_competition",
    "dim_season",
    "dim_position",
    "dim_age_category",
    "dim_source",
    "fact_player_season_stats",
    "etl_rejected",
    "etl_missing_value",
]

for table in tables:

    cur.execute(
        f"SELECT COUNT(*) FROM {table}"
    )

    count = cur.fetchone()[0]

    print(
        f"{table:<30} {count:>10} rows"
    )


print("=" * 65)
print("ETL EXECUTION COMPLETED")
print("=" * 65)


# ============================================================
# 17. CLOSE CONNECTION
# ============================================================

cur.close()
conn.close()
