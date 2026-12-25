"""
9ARTAGI Football Intelligence - Step 5: Matplotlib dashboards.

Reads the KPI view vw_player_season_kpi from PostgreSQL (kpi_views.sql must have
been run once) and saves 7 dashboards as PNG files in ./dashboards/.

Visual identity: #C90020 (red), #191919 (black), #F8F3E8 (cream). No blue.

Honesty rules shown on the charts:
  - rate statistics need at least 450 minutes (small-sample rule)
  - a statistic the source does not report stays empty (NULL); in bar charts an
    unreported value is simply drawn as an empty bar, it is never stored as 0
  - the footer states the source and the seasons covered

Credentials: environment variable PG_PASSWORD (PG_HOST, PG_PORT, PG_DB, PG_USER optional).
"""

import os
import sys
import textwrap
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # draw to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

RED, DARK, CREAM = "#C90020", "#191919", "#F8F3E8"
SAND, GREY, ROSE = "#D9D2C0", "#8A8578", "#E58A99"
MIN_MINUTES = 450
OUT_DIR = Path("dashboards")
FOOTER = ("Source: API-Football, seasons 2022-2024 (free plan) | 9ARTAGI Football Intelligence | "
          "rates need at least 450 minutes | empty = not reported by the source")

TEXT_COLS = {"player_name", "birth_date", "season_label", "club_name", "competition_name",
             "competition_country", "position_name", "age_category"}
SUM_COLS = ["minutes", "goals", "assists", "shots_total", "passes_key", "tackles",
            "interceptions", "duels_total", "duels_won", "saves", "goals_conceded"]


# ---------------------------------------------------------------- helpers

def new_fig(title, ncols=1, size=(11, 6.5)):
    """Create a figure in the project style."""
    fig, axes = plt.subplots(1, ncols, figsize=size, facecolor=CREAM)
    axes = np.atleast_1d(axes)
    for ax in axes:
        ax.set_facecolor(CREAM)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GREY)
        ax.tick_params(colors=DARK, labelsize=9)
    fig.suptitle(title, color=DARK, fontsize=15, fontweight="bold", x=0.02, ha="left")
    fig.text(0.01, 0.005, textwrap.fill(FOOTER, int(size[0] * 12)), fontsize=7, color=GREY)
    return fig, axes


def save(fig, name):
    OUT_DIR.mkdir(exist_ok=True)
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    fig.savefig(OUT_DIR / name, dpi=150, facecolor=CREAM)
    plt.close(fig)
    print("  saved", OUT_DIR / name)


def no_data(ax, message="Not enough data yet\n(at least 450 minutes needed)"):
    ax.text(0.5, 0.5, message, ha="center", va="center", color=GREY, transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])


def prepare(df):
    """Make numeric columns numeric (PostgreSQL NUMERIC arrives as Decimal)."""
    for col in df.columns:
        if col not in TEXT_COLS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    # the source uses both 'Forward' and 'Attacker' for the same role
    df["position_name"] = df["position_name"].replace({"Forward": "Attacker"})
    return df


def per_player(df):
    """One row per player over all seasons: summed counts, rates per 90, main position."""
    d = df.assign(m=df["minutes"].fillna(0))
    totals = d.groupby(["api_player_id", "player_name"])[SUM_COLS].sum(min_count=1).reset_index()
    main_pos = d.loc[d.groupby("api_player_id")["m"].idxmax()].set_index("api_player_id")["position_name"]
    totals["position"] = totals["api_player_id"].map(main_pos)
    totals = totals[totals["minutes"].fillna(0) >= MIN_MINUTES].copy()   # small-sample rule
    p90 = lambda c: totals[c] * 90 / totals["minutes"]
    totals["goals_p90"] = p90("goals")
    totals["assists_p90"] = p90("assists")
    totals["key_passes_p90"] = p90("passes_key")
    totals["def_actions_p90"] = (totals["tackles"] + totals["interceptions"]) * 90 / totals["minutes"]
    totals["conceded_p90"] = p90("goals_conceded")
    totals["save_pct"] = 100 * totals["saves"] / (totals["saves"] + totals["goals_conceded"])
    return totals


# ---------------------------------------------------------------- dashboards

def dash1_coverage():
    """Which player-seasons have data (completeness is shown, never hidden)."""
    cov_path, cand_path = Path("data/clean/coverage.csv"), Path("data/reference/candidates.csv")
    if not (cov_path.exists() and cand_path.exists()):
        print("  skipped dashboard 1 (clean/coverage.csv or candidates.csv missing)")
        return
    cov = pd.read_csv(cov_path, encoding="utf-8-sig")
    cand = pd.read_csv(cand_path, encoding="utf-8-sig")[["api_player_id", "name"]]
    cov = cov.merge(cand, on="api_player_id", how="left")
    cov["name"] = cov["name"].fillna(cov["api_player_id"].astype(str))
    cov["has_data"] = (cov["status"] == "data").astype(int)
    grid = cov.pivot_table(index="name", columns="season", values="has_data", aggfunc="max").fillna(0)
    grid = (grid.assign(total=grid.sum(axis=1)).sort_values("total", ascending=False, kind="stable")
            .drop(columns="total"))
    fig, (ax,) = new_fig("1. Data coverage per player and season", size=(7.5, max(4.5, 0.3 * len(grid) + 2)))
    ax.imshow(grid.values, cmap=ListedColormap([SAND, RED]), aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(grid.columns)))
    ax.set_xticklabels([f"{s}/{str(s + 1)[-2:]}" for s in grid.columns])
    ax.set_yticks(range(len(grid)))
    ax.set_yticklabels(grid.index)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            ax.text(j, i, "data" if grid.values[i, j] else "none", ha="center", va="center",
                    fontsize=8, color=CREAM if grid.values[i, j] else DARK)
    for side in ax.spines.values():
        side.set_visible(False)
    save(fig, "01_data_coverage.png")


def dash2_where(df):
    """Where the players play: minutes by competition country."""
    fig, (ax,) = new_fig("2. Where Tunisian players play (minutes by competition country)")
    g = df.groupby(df["competition_country"].fillna("Unknown"))["minutes"].sum().dropna()
    g = g[g > 0].sort_values().tail(10)
    g = g.rename(index={"World": "International competitions"})   # cups, qualifiers, friendlies
    if g.empty:
        no_data(ax)
    else:
        ax.barh(g.index, g.values, color=[DARK if i == "International competitions" else RED for i in g.index])
        for y, v in enumerate(g.values):
            ax.text(v, y, f" {int(v):,}", va="center", color=DARK, fontsize=8)
        ax.set_xlabel("Minutes played, all seasons", color=DARK)
    save(fig, "02_where_players_play.png")


def dash3_profile(df):
    """Age category and position split of the minutes available in the warehouse."""
    fig, (ax1, ax2) = new_fig("3. Profile of the pool (minutes played)", ncols=2)
    by_age = df.groupby("age_category")["minutes"].sum()
    by_age = by_age[by_age > 0]
    if by_age.empty:
        no_data(ax1)
    else:
        share = by_age / by_age.sum()
        ax1.pie(by_age.values, labels=[n if v >= 0.03 else "" for n, v in share.items()],
                autopct=lambda pct: f"{pct:.0f}%" if pct >= 3 else "", startangle=90,
                colors=[RED, DARK, GREY, SAND, ROSE][:len(by_age)],
                textprops={"color": DARK, "fontsize": 9}, wedgeprops={"edgecolor": CREAM})
        ax1.set_title("By age category (age at season start)", color=DARK, fontsize=10)
    by_pos = df.groupby("position_name")["minutes"].sum()
    by_pos = by_pos[by_pos > 0].sort_values()
    if by_pos.empty:
        no_data(ax2)
    else:
        ax2.barh(by_pos.index, by_pos.values, color=DARK)
        ax2.set_title("By position", color=DARK, fontsize=10)
        ax2.set_xlabel("Minutes", color=DARK)
    save(fig, "03_pool_profile.png")


def dash4_attack(pl):
    """Goals + assists per 90 for attackers and midfielders."""
    fig, (ax,) = new_fig("4. Attacking output per 90 minutes (attackers and midfielders)")
    s = pl[pl["position"].isin(["Attacker", "Midfielder"])].copy()
    s = s[s["goals"].notna() | s["assists"].notna()]
    s["total"] = s["goals_p90"].fillna(0) + s["assists_p90"].fillna(0)
    s = s.sort_values("total").tail(12)
    if s.empty:
        no_data(ax)
    else:
        labels = [f"{n} ({int(m):,} min)" for n, m in zip(s["player_name"], s["minutes"])]
        ax.barh(labels, s["goals_p90"].fillna(0), color=RED, label="Goals per 90")
        ax.barh(labels, s["assists_p90"].fillna(0), left=s["goals_p90"].fillna(0),
                color=DARK, label="Assists per 90")
        ax.margins(x=0.06)
        ax.legend(frameon=False, labelcolor=DARK, fontsize=9)
        ax.set_xlabel("Per 90 minutes (min. 450 minutes played)", color=DARK)
    save(fig, "04_attacking_output.png")


def dash5_midfield_defence(pl):
    """Creativity vs defensive work for midfielders and defenders."""
    fig, (ax,) = new_fig("5. Key passes vs defensive actions per 90 (midfielders, defenders)")
    s = pl[pl["position"].isin(["Midfielder", "Defender"])].dropna(subset=["key_passes_p90", "def_actions_p90"])
    if s.empty:
        no_data(ax, "Not enough reported data yet\n(key passes and tackles are often missing)")
    else:
        offsets = [(7, 7), (7, -12), (-62, 7), (-62, -12)]   # rotate label positions to avoid overlaps
        labelled = set(s.nlargest(15, "minutes")["api_player_id"])   # keep the chart readable
        k = 0
        for pos, color in (("Midfielder", DARK), ("Defender", RED)):
            t = s[s["position"] == pos]
            ax.scatter(t["key_passes_p90"], t["def_actions_p90"], s=t["minutes"] / 8,
                       color=color, alpha=0.75, edgecolor=CREAM)
            for _, r in t[t["api_player_id"].isin(labelled)].iterrows():
                ax.annotate(r["player_name"], (r["key_passes_p90"], r["def_actions_p90"]),
                            fontsize=7, color=DARK, xytext=offsets[k % 4], textcoords="offset points")
                k += 1
        from matplotlib.lines import Line2D
        ax.legend(handles=[Line2D([], [], marker="o", linestyle="", color=c, markersize=9, label=n)
                           for n, c in (("Midfielder", DARK), ("Defender", RED))],
                  frameon=False, labelcolor=DARK, loc="upper left")
        ax.set_xlabel("Key passes per 90", color=DARK)
        ax.set_ylabel("Tackles + interceptions per 90", color=DARK)
        ax.text(0.99, 0.01, "bubble size = minutes | names shown for the 15 players with most minutes", transform=ax.transAxes, ha="right",
                fontsize=7, color=GREY)
    save(fig, "05_midfield_defence.png")


def dash6_goalkeepers(pl):
    """Goalkeepers: save percentage and goals conceded per 90."""
    fig, (ax1, ax2) = new_fig("6. Goalkeepers (min. 450 minutes)", ncols=2)
    s = pl[(pl["position"] == "Goalkeeper") & pl["saves"].notna()].copy()
    # Plausibility rule: 'goals conceded = 0' next to many saves over a long period is almost
    # certainly a gap in the source, not a real record. Such rows are excluded and named on the chart.
    suspect = s[(s["goals_conceded"] == 0) & (s["saves"] > 0) & (s["minutes"] >= 900)]
    s = s.drop(suspect.index)
    if len(suspect):
        names = ", ".join(f"{n} ({int(v)} saves)" for n, v in zip(suspect["player_name"], suspect["saves"]))
        fig.text(0.01, 0.075, "Excluded, goals conceded reported as 0 (likely missing in the source): " + names,
                 fontsize=8, color=RED)
    if s.empty:
        no_data(ax1)
        no_data(ax2)
    else:
        s["faced"] = s["saves"] + s["goals_conceded"]
        s["label"] = [f"{n}\n{int(m):,} min" for n, m in zip(s["player_name"], s["minutes"])]
        a = s.dropna(subset=["save_pct"]).sort_values("save_pct")
        ax1.barh(a["label"], a["save_pct"], color=RED)
        for y, (v, f) in enumerate(zip(a["save_pct"], a["faced"])):
            ax1.text(min(v, 100) - 2, y, f"{v:.0f}% of {int(f)} shots", va="center", ha="right",
                     color=CREAM, fontsize=8)
        ax1.set_title("Save % (saves / shots on target faced, approx.)", color=DARK, fontsize=10)
        ax1.set_xlim(0, 100)
        b = s.dropna(subset=["conceded_p90"]).sort_values("conceded_p90", ascending=False)
        ax2.barh(b["label"], b["conceded_p90"], color=DARK)
        for y, v in enumerate(b["conceded_p90"]):
            ax2.text(v, y, f" {v:.2f}", va="center", color=DARK, fontsize=9)
        ax2.margins(x=0.15)
        ax2.set_title("Goals conceded per 90 (lower is better)", color=DARK, fontsize=10)
    save(fig, "06_goalkeepers.png")


def dash7_development(df):
    """Rating per season for the players with the most minutes (development over time)."""
    fig, (ax,) = new_fig("7. Development: average rating per season (minutes-weighted)")
    d = df[df["rating"].notna() & (df["minutes"].fillna(0) > 0)].copy()
    d["w"] = d["rating"] * d["minutes"]
    ps = d.groupby(["player_name", "season_year"]).agg(w=("w", "sum"), m=("minutes", "sum")).reset_index()
    ps = ps[ps["m"] >= MIN_MINUTES / 2]                   # at least 225 minutes in the season
    ps["rating"] = ps["w"] / ps["m"]
    seasons_per_player = ps.groupby("player_name")["season_year"].nunique()
    keep = seasons_per_player[seasons_per_player >= 2].index
    top = ps[ps["player_name"].isin(keep)].groupby("player_name")["m"].sum().sort_values().tail(8).index
    if len(top) == 0:
        no_data(ax, "Not enough data yet\n(2 seasons with at least 225 minutes needed)")
    else:
        colors = [RED, DARK, GREY, ROSE, "#7A0013", "#4A4A4A", "#8A6D3B", "#B5465A"]
        for color, name in zip(colors, top):
            t = ps[ps["player_name"] == name].sort_values("season_year")
            ax.plot(t["season_year"], t["rating"], marker="o", color=color, label=name, linewidth=2)
        ax.set_xticks([2022, 2023, 2024])
        ax.set_xticklabels(["2022/23", "2023/24", "2024/25"])
        ax.set_ylabel("Average rating", color=DARK)
        ax.legend(frameon=False, labelcolor=DARK, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    save(fig, "07_development.png")


def dash8_data_quality():
    """Field-level missingness by reason; missing values remain visible."""
    path = Path("data/clean/missing_value_profile.csv")
    fig, (ax,) = new_fig("8. Data quality: missing values by field and reason", size=(11, 7))
    if not path.exists():
        no_data(ax, "Missing-value profile not found\n(run pipeline/clean_stats.py first)")
        save(fig, "08_data_quality_missingness.png")
        return

    profile = pd.read_csv(path, encoding="utf-8-sig")
    if profile.empty:
        no_data(ax, "No missing values recorded")
        save(fig, "08_data_quality_missingness.png")
        return

    pivot = profile.pivot_table(
        index="field_name", columns="missing_reason",
        values="missing_percentage", aggfunc="sum", fill_value=0
    )
    totals = pivot.sum(axis=1).sort_values().tail(18)
    pivot = pivot.loc[totals.index]
    reason_colors = {
        "SOURCE_NOT_REPORTED": RED,
        "NOT_APPLICABLE": GREY,
        "UNKNOWN_MISSING": SAND,
        "SOURCE_ERROR": "#7A0013",
        "NOT_LOADED": ROSE
    }
    left = np.zeros(len(pivot))
    y = np.arange(len(pivot))
    for reason in pivot.columns:
        values = pivot[reason].to_numpy(dtype=float)
        ax.barh(y, values, left=left, color=reason_colors.get(reason, DARK),
                label=reason.replace("_", " ").title())
        left += values
    ax.set_yticks(y)
    ax.set_yticklabels(pivot.index)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Missing records (%)", color=DARK)
    ax.legend(frameon=False, labelcolor=DARK, fontsize=8, loc="lower right")
    ax.grid(axis="x", alpha=0.15)
    ax.set_axisbelow(True)
    save(fig, "08_data_quality_missingness.png")


# ---------------------------------------------------------------- main

def load_view():
    import psycopg2
    password = os.environ.get("PG_PASSWORD")
    if not password:
        sys.exit("Set your PostgreSQL password first:  $env:PG_PASSWORD='your_password'")
    conn = psycopg2.connect(host=os.environ.get("PG_HOST", "localhost"),
                            port=os.environ.get("PG_PORT", "5432"),
                            dbname=os.environ.get("PG_DB", "artagi_dw"),
                            user=os.environ.get("PG_USER", "postgres"), password=password)
    warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
    df = pd.read_sql_query("SELECT * FROM vw_player_season_kpi", conn)
    conn.close()
    return prepare(df)


def build_all(df):
    pl = per_player(df)
    print(f"{len(df)} player-season rows | {len(pl)} players with at least {MIN_MINUTES} minutes")
    dash1_coverage()
    dash2_where(df)
    dash3_profile(df)
    dash4_attack(pl)
    dash5_midfield_defence(pl)
    dash6_goalkeepers(pl)
    dash7_development(df)
    dash8_data_quality()


if __name__ == "__main__":
    build_all(load_view())
    print("Done. Open the ./dashboards/ folder.")
