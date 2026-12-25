# 9ARTAGI BI — Project Audit and Correction Record

**Reference:** `DWH Project Anglo.pdf` (University of Sousse, Data Warehouse project specifications)
**Project archive audited:** `9artagi_bi (2).zip`
**Audit date:** 2026-12-22

## Executive result

The ZIP already contained a real PostgreSQL constellation schema, a pygramETL player-statistics loader, a team-standings ETL script, seven Matplotlib dashboard outputs, a FastAPI service and a React BI interface. The earlier notebooks were behind the codebase and did not accurately demonstrate the final pipeline.

The project is technically aligned with most mandatory course requirements. The main weakness was not the absence of ETL; it was incomplete field-level missing-value management, insufficiently auditable rejection handling, stale notebooks, and a standings fact table that remained empty because the API request quota was exhausted.

## Evidence from the supplied archive

- 183 raw JSON files in `data/raw/`.
- 142 player-season API responses in the supported 2022–2024 scope.
- 126 responses with data and 16 successful empty responses.
- 498 flattened statistics rows before validation.
- 458 accepted player-season rows.
- 40 rejected rows: 23 missing team/competition identifiers and 17 with neither minutes nor appearances.
- 458 rows in `fact_player_season_stats` in the supplied PostgreSQL export.
- 0 rows in `fact_team_standings` in the supplied export.
- Seven Matplotlib PNG dashboards already existed.
- The supplied ETL audit showed the player-season loader inserting and later re-running with 458 unchanged rows. The standings execution reported a rate-limit stop and zero loaded rows.

## Specification eligibility

| Requirement | Evidence | Result |
|---|---|---|
| Relevant decision-analysis topic | Tunisian football player intelligence | Meets |
| Multiple data sources | API-Football, Wikidata and CSV reference data | Meets |
| Multidimensional model | Constellation with shared dimensions | Meets |
| PostgreSQL warehouse | SQL schema and exported populated tables | Meets |
| Pandas cleaning | `pipeline/clean_stats.py` | Implemented; strengthened in this correction |
| pygramETL | `CachedDimension`, `FactTable`, `ConnectionWrapper` | Implemented; strengthened in this correction |
| Matplotlib dashboards | Seven existing outputs | Implemented; eighth quality dashboard added |
| Initial/incremental loading | Natural keys and insert/update logic | Implemented |
| Automation | `run_pipeline.py`, `run.bat` | Implemented; partial runs now distinguished |
| Documentation | README, notebooks, SQL | Updated |

The official specification requires Matplotlib dashboards, not only Power BI. Power BI remains an optional extension.

## Corrections included

### 1. Raw profiling
- Added `pipeline/profile_raw.py`.
- Profiles every current raw JSON file.
- Records file size, SHA-256, endpoint, result count, response status and errors.
- Leaves raw files unchanged.
- Writes `data/profiling/raw_inventory.csv` and `profiling_manifest.json`.

### 2. Pandas cleaning
- Reworked `pipeline/clean_stats.py`.
- Retains the original 2022–2024 player-season scope.
- Retains the original rejection rules for missing team/competition identifiers and rows with no playing data.
- Standardizes strings and numeric types.
- Validates negative statistics and rating/percentage ranges.
- Flags inconsistent metric relationships without silently changing their values.
- Keeps unavailable performance measures as NULL; no statistical zero imputation.
- Separates position-specific not-applicable goalkeeper metrics from source-not-reported values.
- Produces `missing_value_ledger.csv`, `missing_value_profile.csv`, `post_cleaning_quality.csv`, `api_response_issues.csv`, `quality_report.txt` and `cleaning_manifest.json`.
- Asserts `input rows = accepted rows + rejected rows`.

### 3. PostgreSQL and pygramETL
- Added `source_file` and `etl_run_id` lineage columns to fact tables.
- Added `etl_missing_value` for field-level missingness reasons.
- Added migration `sql/migrations/001_missing_value_lineage.sql` for existing databases.
- Updated the player-statistics loader to write missingness records and append rejected records without truncating historical audit evidence.
- Included all relevant dimension-key and quality-flag changes in update detection.
- Updated standings loading to preserve source-file lineage.
- Updated standings status to `partial` when API quota or source availability prevents completion.
- Updated the pipeline runner to continue to dashboards after a partial standings step without marking the full pipeline successful.

### 4. Matplotlib and BI interface
- Added `08_data_quality_missingness.png` to the Matplotlib dashboard suite.
- Added `vw_data_quality_missingness` and `vw_etl_run_summary` SQL views.
- Added missingness-reason visibility to the FastAPI quality endpoint and React Data Quality page.
- Kept the existing red/black/cream visual identity.

### 5. Notebooks
- Replaced stale/duplicated notebook logic with notebooks that call the maintained scripts.
- Removed the previous hardcoded 83-file assertion and inconsistent `data/cleaned` path.
- Made Notebook 03 demonstrate the actual pygramETL loader, migration, standings partial status and Matplotlib generation.

## Re-run results for the corrected Pandas cleaner

The corrected cleaner was executed against the raw files included in the ZIP:

| Measure | Result |
|---|---:|
| Raw JSON files | 183 |
| Player-season responses | 142 |
| Responses with data | 126 |
| Empty responses | 16 |
| Statistics rows before validation | 498 |
| Accepted rows | 458 |
| Rejected rows | 40 |
| Missing-field ledger entries | 7,638 |

Missingness reasons in the accepted player-season dataset:

| Reason | Entries |
|---|---:|
| `SOURCE_NOT_REPORTED` | 6,092 |
| `NOT_APPLICABLE` | 1,317 |
| `UNKNOWN_MISSING` | 229 |

Examples of missingness rates:
- `passes_accuracy`: 92.36% missing.
- `blocks`: 80.57% missing.
- `shots_on`: 75.11% missing.
- `assists`: 72.27% missing.
- `passes_key`: 71.40% missing.

These are source-availability measurements, not proof that the cleaning pipeline failed. The correct treatment is to retain NULL and expose the reason. The three goalkeeper-only fields are classified as not applicable for outfield players, rather than being filled with zero.

## Validation performed in this environment

- `profile_raw.py` executed successfully against the supplied raw files.
- `clean_stats.py` executed successfully and reproduced 458 accepted / 40 rejected records.
- The new Matplotlib missingness chart was generated successfully.
- Python source files passed syntax parsing.
- Updated notebooks passed notebook-format validation.

## Not yet verified against the user's local database

A live PostgreSQL connection and the user's credentials were not available in this audit environment. Therefore:
- The migration has not been executed against the user's actual `artagi_dw`.
- The modified pygramETL loader has not been run against that database.
- The full eight-chart dashboard run has not been re-executed from the live warehouse.
- The standings fact table remains dependent on valid API-Football standings payloads and request quota.

These steps must be performed locally after applying the migration. Do not claim that the live warehouse is fully updated until the SQL migration and ETL run succeed.

## Recommended local execution order

1. Back up the PostgreSQL database.
2. Apply `sql/migrations/001_missing_value_lineage.sql`.
3. Run `python pipeline/profile_raw.py`.
4. Run `python pipeline/clean_stats.py`.
5. Run `python pipeline/load_warehouse.py`.
6. Run `python pipeline/standings_etl.py` (partial status is acceptable if the provider quota is exhausted; it must not be presented as full success).
7. Run `python pipeline/dashboards.py`.
8. Refresh the API/export snapshot and inspect the Data Quality page.
9. Verify `etl_audit`, `etl_rejected`, `etl_missing_value`, `fact_player_season_stats` and `fact_team_standings`.

## Important conclusion

The project should not attempt to eliminate all missing values through imputation. It should make missing values understandable, traceable and safe for decision-making. A source that does not report a statistic cannot be repaired by Pandas; the pipeline must preserve that limitation honestly.
