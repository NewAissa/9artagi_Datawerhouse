"""Data quality and ETL monitoring dashboards."""
import matplotlib.pyplot as plt
from .common import optional_query, save_figure

def generate_dashboard():
    missing = optional_query("""
        SELECT dataset, field_name, missing_reason, SUM(missing_count) AS missing_count
        FROM public.vw_data_quality_missingness
        GROUP BY dataset, field_name, missing_reason
        ORDER BY missing_count DESC
        LIMIT 20
    """, "Data quality missingness")

    if missing is not None:
        missing["label"] = (
            missing["dataset"].astype(str) + " | " +
            missing["field_name"].astype(str) + " | " +
            missing["missing_reason"].astype(str)
        )
        plot = missing.sort_values("missing_count")
        fig, ax = plt.subplots(figsize=(13, 7))
        ax.barh(plot["label"], plot["missing_count"])
        ax.set_title("Missing Values by Dataset, Field and Reason")
        ax.set_xlabel("Missing count")
        save_figure(fig, "04_missing_values.png")

    runs = optional_query("""
        SELECT run_id, step, rows_read, rows_loaded, rows_rejected, status
        FROM public.vw_etl_run_summary
        ORDER BY run_id DESC
        LIMIT 20
    """, "ETL run monitoring")

    if runs is not None:
        runs = runs.sort_values("run_id")
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(runs["run_id"], runs["rows_read"], marker="o", label="Read")
        ax.plot(runs["run_id"], runs["rows_loaded"], marker="o", label="Loaded")
        ax.plot(runs["run_id"], runs["rows_rejected"], marker="o", label="Rejected")
        ax.set_title("ETL Run Reconciliation")
        ax.set_xlabel("ETL run ID")
        ax.set_ylabel("Rows")
        ax.legend()
        save_figure(fig, "05_etl_monitoring.png")
