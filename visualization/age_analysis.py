"""Age and performance analysis."""
import matplotlib.pyplot as plt
from .common import optional_query, save_figure

def generate_dashboard():
    df = optional_query("""
        SELECT age_at_season_start AS age, goals_p90, assists_p90, rating
        FROM public.vw_player_season_kpi
        WHERE enough_minutes IS TRUE
          AND age_at_season_start IS NOT NULL
    """, "Age analysis")
    if df is None:
        return

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for column, label in (("goals_p90", "Goals per 90"), ("assists_p90", "Assists per 90")):
        valid = df.dropna(subset=[column])
        axes[0].scatter(valid["age"], valid[column], alpha=0.65, label=label)
    axes[0].set_title("Age vs attacking output")
    axes[0].set_xlabel("Age at season start")
    axes[0].set_ylabel("Per 90 minutes")
    axes[0].legend()

    rating = df.dropna(subset=["rating"])
    if not rating.empty:
        rating.groupby("age", as_index=False)["rating"].mean().plot(
            x="age", y="rating", marker="o", ax=axes[1], legend=False
        )
    axes[1].set_title("Average rating by age")
    axes[1].set_xlabel("Age at season start")
    axes[1].set_ylabel("Average rating")
    save_figure(fig, "02_age_analysis.png")
