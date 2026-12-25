# 9ARTAGI Matplotlib dashboards

## Included dashboards
- Player performance (goals and assists per 90 minutes)
- Age/performance analysis
- Scouting scores
- Missing-value monitoring
- ETL run reconciliation

## Install dependencies
From the project root, run:

```powershell
python -m pip install pandas matplotlib sqlalchemy psycopg2-binary
```

If these packages are already installed, no reinstall is needed.

## Configure PostgreSQL
The scripts use `DATABASE_URL` if it is defined. Otherwise they accept:
- `PG_USER`
- `PG_PASSWORD`
- optional `PG_HOST` (default `localhost`)
- optional `PG_PORT` (default `5432`)
- optional `PG_DATABASE` (default `artagi_dw`)

Example for the current PowerShell session (replace the password locally):

```powershell
$env:PG_USER = "postgres"
$env:PG_PASSWORD = "YOUR_POSTGRES_PASSWORD"
$env:PG_HOST = "localhost"
$env:PG_PORT = "5432"
$env:PG_DATABASE = "artagi_dw"
```

Do not commit credentials to Git or put them in the ZIP.

## Run
Extract the `visualization` folder and `run_matplotlib.ps1` into the root of `C:\9artagi_bi`, alongside `pipeline`, `api`, `web`, and `sql`.

```powershell
Set-Location "C:\9artagi_bi"
.\run_matplotlib.ps1
```

Or:

```powershell
python -m visualization.run_dashboards
```

Images are generated in `reports\matplotlib`.

## Notes
- The scripts query the PostgreSQL views; they do not modify ETL or warehouse data.
- Optional dashboard queries are skipped with a message if a view is absent or returns no rows.
- The KPI dashboard expects `public.vw_player_season_kpi`.
- Scouting expects `public.vw_scouting_players`.
- Quality monitoring expects `public.vw_data_quality_missingness` and `public.vw_etl_run_summary`.
- `age_at_season_start` is expected in the KPI view. If your installed view uses a different age column, update that query to the actual column name.
