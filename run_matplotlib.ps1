# Run from the 9ARTAGI project root.
$ErrorActionPreference = "Stop"
if (-not $env:DATABASE_URL -and (-not $env:PG_USER -or -not $env:PG_PASSWORD)) {
    throw "Set DATABASE_URL, or set PG_USER and PG_PASSWORD before running."
}
python -m visualization.run_dashboards
if ($LASTEXITCODE -ne 0) { throw "Matplotlib dashboard generation failed." }
