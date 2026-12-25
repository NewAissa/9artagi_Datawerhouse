"""PostgreSQL connection shared by all Matplotlib dashboards."""
import os
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

def _build_url():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    # Supports the project's common PG_* environment variables.
    required = ("PG_USER", "PG_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Database configuration missing. Set DATABASE_URL, or set "
            "PG_USER and PG_PASSWORD (optionally PG_HOST, PG_PORT, PG_DATABASE)."
        )

    return URL.create(
        "postgresql+psycopg2",
        username=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
        host=os.getenv("PG_HOST", "localhost"),
        port=int(os.getenv("PG_PORT", "5432")),
        database=os.getenv("PG_DATABASE", "artagi_dw"),
    )

engine = create_engine(_build_url(), pool_pre_ping=True)
