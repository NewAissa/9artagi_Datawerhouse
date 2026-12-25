"""Matplotlib SVG dashboard endpoints for the existing 9ARTAGI FastAPI app."""
from io import BytesIO

import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from matplotlib.backends.backend_svg import FigureCanvasSVG
from matplotlib.figure import Figure

from . import data
from .main import F

router = APIRouter()

RED = "#C90020"
CREAM = "#F8F3E8"
MUTED = "#B9B0A0"
PANEL = "#232020"
GRID = "#51464A"

@router.get("/api/matplotlib/overview.svg")
def matplotlib_overview(f: F = Depends()):
    rows, pall, qualified = f.apply()
    fig = Figure(figsize=(14, 8), facecolor="#191919", layout="constrained")
    axes = fig.subplots(2, 2)

    def style(ax, title, ylabel=""):
        ax.set_facecolor(PANEL)
        ax.set_title(title, color=CREAM, fontsize=12, fontweight="bold", loc="left", pad=12)
        ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
        ax.tick_params(colors=MUTED, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color(GRID)
        ax.grid(axis="y", color=GRID, alpha=.55, linewidth=.6)
        ax.set_axisbelow(True)

    # 1. Top qualified players by goals per 90 minutes.
    ax = axes[0, 0]
    if len(qualified) and "goals_p90" in qualified:
        top = qualified.dropna(subset=["goals_p90"]).nlargest(10, "goals_p90").sort_values("goals_p90")
        if len(top):
            ax.barh(top["player_name"].astype(str), top["goals_p90"], color=RED)
            style(ax, "TOP PLAYERS · GOALS / 90", "Goals per 90 minutes")
        else:
            style(ax, "TOP PLAYERS · GOALS / 90")
            ax.text(.5, .5, "No reported goals data", color=CREAM, ha="center", transform=ax.transAxes)
    else:
        style(ax, "TOP PLAYERS · GOALS / 90")
        ax.text(.5, .5, "No qualified player data", color=CREAM, ha="center", transform=ax.transAxes)

    # 2. Seasonal goals and assists.
    ax = axes[0, 1]
    if len(rows) and {"season_year", "goals", "assists"}.issubset(rows.columns):
        season = rows.groupby("season_year")[["goals", "assists"]].sum(min_count=1)
        season.plot(kind="bar", ax=ax, color=[RED, CREAM], width=.7)
        style(ax, "GOALS & ASSISTS · SEASON", "Reported totals")
        ax.set_xlabel("Season", color=MUTED, fontsize=9)
        ax.legend(facecolor=PANEL, edgecolor=GRID, labelcolor=CREAM, fontsize=8)
    else:
        style(ax, "GOALS & ASSISTS · SEASON")
        ax.text(.5, .5, "Season data unavailable", color=CREAM, ha="center", transform=ax.transAxes)

    # 3. Minutes by age category.
    ax = axes[1, 0]
    if len(rows) and {"age_category", "minutes"}.issubset(rows.columns):
        age = rows.groupby("age_category")["minutes"].sum().sort_values()
        ax.barh(age.index.astype(str), age.values, color=RED)
        style(ax, "MINUTES · AGE CATEGORY", "Minutes")
    else:
        style(ax, "MINUTES · AGE CATEGORY")
        ax.text(.5, .5, "Age data unavailable", color=CREAM, ha="center", transform=ax.transAxes)

    # 4. Minutes by playing position.
    ax = axes[1, 1]
    if len(rows) and {"position_name", "minutes"}.issubset(rows.columns):
        pos = rows.groupby("position_name")["minutes"].sum().sort_values()
        ax.barh(pos.index.astype(str), pos.values, color=RED)
        style(ax, "MINUTES · PLAYING POSITION", "Minutes")
    else:
        style(ax, "MINUTES · PLAYING POSITION")
        ax.text(.5, .5, "Position data unavailable", color=CREAM, ha="center", transform=ax.transAxes)

    for ax in axes.flat:
        ax.tick_params(axis="x", colors=MUTED, labelsize=8)
        ax.tick_params(axis="y", colors=MUTED, labelsize=8)
        ax.xaxis.label.set_color(MUTED)
        ax.yaxis.label.set_color(MUTED)

    output = BytesIO()
    FigureCanvasSVG(fig).print_svg(output)
    return Response(content=output.getvalue(), media_type="image/svg+xml",
                    headers={"Cache-Control": "no-store"})
