"""Shared helpers for dashboard generation."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import text
from .db_connection import engine

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "reports" / "matplotlib"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def read_query(sql):
    with engine.connect() as connection:
        return pd.read_sql_query(text(sql), connection)

def save_figure(fig, filename):
    path = OUTPUT_DIR / filename
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] {path}")

def optional_query(sql, label):
    try:
        df = read_query(sql)
        if df.empty:
            print(f"[SKIP] {label}: query returned no rows.")
            return None
        return df
    except Exception as exc:
        print(f"[SKIP] {label}: {exc}")
        return None
