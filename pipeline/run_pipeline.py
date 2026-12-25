"""
9ARTAGI Football Intelligence - Step 6: run the whole refresh in one command.

Usage (from the 9artagi_bi folder):
    python run_pipeline.py                 -> extract, profile, clean, load, standings, dashboards  (daily refresh)
    python run_pipeline.py all             -> resolve, extract, profile, clean, load, standings, dashboards
    python run_pipeline.py clean load      -> only the steps you name, in the order given

Each step is one of our scripts. The runner:
  - stops at the first failing step (a later step never works on broken data),
  - writes everything to logs/pipeline_<date_time>.log (traceability),
  - writes logs/last_success.txt after a complete run ("last successful update"),
  - can be started by the Windows Task Scheduler for the automatic incremental load.

Every step is idempotent, so running the pipeline twice creates no duplicates.
"""

import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STEPS = {
    "profile": "pipeline/profile_raw.py",
    "resolve": "pipeline/resolve_players.py",          # match new players to API ids (uses API quota)
    "extract": "pipeline/extract_player_seasons.py",   # pull missing player-seasons (uses API quota)
    "clean": "pipeline/clean_stats.py",                # Pandas cleaning
    "load": "pipeline/load_warehouse.py",              # pygramETL load into PostgreSQL
    "standings": "pipeline/standings_etl.py",          # second fact table: league tables (uses API quota)
    "dashboards": "pipeline/dashboards.py",            # Matplotlib dashboards
}
DEFAULT_ORDER = ["extract", "profile", "clean", "load", "standings", "dashboards"]
FULL_ORDER = ["resolve", "extract", "profile", "clean", "load", "standings", "dashboards"]


def choose_steps(args):
    if not args:
        return DEFAULT_ORDER
    if args == ["all"]:
        return FULL_ORDER
    unknown = [a for a in args if a not in STEPS]
    if unknown:
        sys.exit(f"Unknown step(s): {unknown}. Choose from: {list(STEPS)} or 'all'.")
    return args


def main():
    steps = choose_steps(sys.argv[1:])

    # Fail early if a needed secret is missing (credentials live in environment variables)
    if any(s in steps for s in ("load", "standings", "dashboards")) and not os.environ.get("PG_PASSWORD"):
        sys.exit("Set PG_PASSWORD first:  $env:PG_PASSWORD='your_password'")
    if "resolve" in steps and not os.environ.get("API_FOOTBALL_KEY"):
        sys.exit("Set API_FOOTBALL_KEY to run Wikidata entity resolution.")

    Path("logs").mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = Path("logs") / f"pipeline_{stamp}.log"
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    results = []

    with log_path.open("w", encoding="utf-8") as log:
        def say(text):
            print(text)
            log.write(text + "\n")
            log.flush()

        say(f"Pipeline started {datetime.now(timezone.utc).isoformat(timespec='seconds')} | steps: {steps}")
        for step in steps:
            script = STEPS[step]
            say(f"\n===== STEP {step} ({script}) =====")
            started = time.time()
            process = subprocess.Popen([sys.executable, script], stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                       errors="replace", env=env)
            for line in process.stdout:
                say(line.rstrip("\n"))
            code = process.wait()
            seconds = round(time.time() - started)
            if code == 0:
                status = "OK"
            elif code == 2:
                status = "PARTIAL"
                say(f"Step '{step}' completed partially; continuing with downstream steps.")
            else:
                status = f"FAILED (exit {code})"
            results.append((step, status, seconds))
            if code not in (0, 2):
                say(f"\nStep '{step}' failed. Pipeline stopped; later steps were not run.")
                break

        say("\n===== SUMMARY =====")
        for step, status, seconds in results:
            say(f"  {step:<11} {status:<18} {seconds}s")
        all_steps_finished = len(results) == len(steps) and all(
            r[1] in ("OK", "PARTIAL") for r in results
        )
        complete = all_steps_finished and all(r[1] == "OK" for r in results)
        full_run = steps == DEFAULT_ORDER or steps == FULL_ORDER
        if complete and full_run:
            Path("logs/last_success.txt").write_text(
                datetime.now(timezone.utc).isoformat(timespec="seconds") + "\n", encoding="utf-8")
            say("Full pipeline complete. Last successful update saved in logs/last_success.txt")
        elif complete:
            say("Selected stages completed successfully. Full-pipeline timestamp was not updated.")
        elif all_steps_finished:
            say("Pipeline finished with PARTIAL steps. Full-success timestamp was not updated.")
        say(f"Log: {log_path}")
    sys.exit(0 if all_steps_finished else 1)


if __name__ == "__main__":
    main()
