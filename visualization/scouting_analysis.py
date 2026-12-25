"""Scouting score dashboard from vw_scouting_players."""
import matplotlib.pyplot as plt
from .common import optional_query, save_figure

def generate_dashboard():
    df = optional_query("""
        SELECT player_name, score, confidence_level, monitoring_priority
        FROM public.vw_scouting_players
        WHERE score IS NOT NULL
        ORDER BY score DESC
        LIMIT 15
    """, "Scouting analysis")
    if df is None:
        return

    df = df.sort_values("score")
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.barh(df["player_name"], df["score"])
    ax.set_title("Top Scouting Profiles")
    ax.set_xlabel("Scouting score")
    ax.set_ylabel("Player")
    save_figure(fig, "03_scouting_analysis.png")
