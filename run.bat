@echo off
rem 9ARTAGI - one entry point.   run.bat setup | pipeline [steps] | dev | export
cd /d "%~dp0"
if "%1"=="setup" goto setup
if "%1"=="pipeline" goto pipeline
if "%1"=="dev" goto dev
if "%1"=="export" goto export
echo Usage: run.bat setup ^| pipeline [resolve extract profile clean load standings dashboards ^| all] ^| dev ^| export
goto end

:setup
python -m pip install -r requirements.txt -r api\requirements.txt
cd web && call npm install
goto end

:pipeline
call :secrets
python pipeline\run_pipeline.py %2 %3 %4 %5 %6 %7
goto end

:export
call :secrets
python pipeline\export_warehouse.py
goto end

:dev
rem Without PG_PASSWORD the API reads the CSV snapshot in exports\ ; with it, the live warehouse.
if "%PG_PASSWORD%"=="" set /p PG_PASSWORD=PostgreSQL password (empty = use exports snapshot):
start "9ARTAGI API" cmd /k "cd api && python -m uvicorn app.main:app --port 8000"
start "9ARTAGI Web" cmd /k "cd web && npm run dev"
echo Open http://localhost:5173
goto end

:secrets
if "%PG_PASSWORD%"=="" set /p PG_PASSWORD=PostgreSQL password:
if "%API_FOOTBALL_KEY%"=="" set /p API_FOOTBALL_KEY=API-Football key (empty if not needed):
exit /b

:end
