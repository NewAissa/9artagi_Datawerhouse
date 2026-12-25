"""Player performance dashboard from vw_player_season_kpi."""
import matplotlib.pyplot as plt
from .common import optional_query, save_figure

def generate_dashboard():
    df = optional_query("""
        SELECT player_name, goals_p90, assists_p90
        FROM public.vw_player_season_kpi
        WHERE enough_minutes IS TRUE
          AND (goals_p90 IS NOT NULL OR assists_p90 IS NOT NULL)
        ORDER BY goals_p90 DESC NULLS LAST
        LIMIT 15
    """, "Player performance")
    if df is None:
        return

    fig, ax = plt.subplots(figsize=(13, 6))
    df = df.fillna(0).set_index("player_name")
    df[["goals_p90", "assists_p90"]].plot(kind="bar", ax=ax)
    ax.set_title("Top Player Performance — Per 90 Minutes")
    ax.set_xlabel("Player")
    ax.set_ylabel("Actions per 90 minutes")
    ax.legend(["Goals / 90", "Assists / 90"])
    ax.tick_params(axis="x", rotation=45)
    save_figure(fig, "01_player_performance.png")
