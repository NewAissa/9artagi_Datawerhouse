"""9ARTAGI API. Run from the api folder:  uvicorn app.main:app --port 8000"""
import json
import math
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import data
from .scoring import POSITION_KPIS, aggregate, percentiles, rank_group

app = FastAPI(title="9ARTAGI API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET"])
USED = ["rating", "goals", "assists", "shots_total", "passes_key", "tackles", "interceptions",
        "duels_total", "dribbles_attempts", "saves", "goals_conceded"]


def J(x):
    """JSON-safe: NaN/NA -> null, numpy -> python. Missing stays null, never 0."""
    if isinstance(x, dict):
        return {k: J(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [J(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if math.isnan(x) else round(float(x), 4)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return None if x is pd.NA or x is pd.NaT else x


class F:
    def __init__(self, seasons: Optional[str] = None, countries: Optional[str] = None,
                 ages: Optional[str] = None, min_minutes: int = Query(450, ge=0, le=3000)):
        self.seasons = [int(s) for s in seasons.split(",")] if seasons else None
        self.countries = countries.split("|") if countries else []
        self.ages = ages.split(",") if ages else []
        self.min_minutes = min_minutes

    def apply(self):
        kpi, st, audit, rej, source = data.load()
        rows = kpi if self.seasons is None else kpi[kpi["season_year"].isin(self.seasons)]
        if self.countries:
            rows = rows[rows["competition_country"].isin(self.countries)]
        pall = aggregate(rows) if len(rows) else pd.DataFrame()
        if self.ages and len(pall):
            pall = pall[pall["age_category"].isin(self.ages)]
        pl = pall[pall["minutes"].fillna(0) >= self.min_minutes] if len(pall) else pall
        return rows, pall, pl


@app.get("/api/meta")
def meta():
    kpi, st, audit, rej, source = data.load()
    ok = audit[audit["status"] == "success"]["finished_at"].max() if len(audit) else None
    return J({"source": source, "lastSuccess": ok,
              "seasons": sorted(kpi["season_year"].dropna().astype(int).unique().tolist()),
              "countries": sorted(kpi["competition_country"].dropna().unique().tolist()),
              "ages": ["U17", "U20", "U23", "Senior", "Unknown"],
              "kpis": {p: [{"key": c, "label": l, "higher": h} for c, l, h in k] for p, k in POSITION_KPIS.items()}})


@app.get("/api/overview")
def overview(f: F = Depends()):
    rows, pall, pl = f.apply()
    if rows.empty:
        return {"empty": True}
    mins = rows.groupby(rows["competition_country"].fillna("Unknown"))["minutes"].sum()
    mins = mins[mins > 0].rename(index={"World": "International"}).sort_values(ascending=False)
    age = rows.groupby("age_category")["minutes"].sum()
    pos = rows.groupby("position_name")["minutes"].sum()
    sea = rows.groupby("season_year")[["goals", "assists"]].sum(min_count=1).reset_index()
    total = float(rows["minutes"].sum())
    young = float(age[age.index.isin(["U17", "U20", "U23"])].sum())
    played = rows[rows["minutes"].fillna(0) > 0]
    src = "vw_player_season_kpi"
    seasons = f"{int(rows['season_year'].min())}-{int(rows['season_year'].max())}"
    insights = [
        {"kind": "Fact", "text": f"Players aged U23 or younger account for {young / total:.0%} of the minutes in the selection.",
         "metric": f"{int(young):,} of {int(total):,} minutes", "context": "share of all monitored minutes", "period": seasons, "source": src},
        {"kind": "Fact", "text": f"{mins.index[0]} is the country where the most minutes are played.",
         "metric": f"{mins.iloc[0] / total:.0%} of minutes", "context": f"{len(mins)} countries in the selection", "period": seasons, "source": src},
        {"kind": "Statistical", "text": f"A rating is reported for {played['rating'].notna().mean():.0%} of player-seasons with minutes.",
         "metric": f"{int(played['rating'].notna().sum())} of {len(played)} rows", "context": "limit of the source, not a pipeline error", "period": seasons, "source": src}]
    return J({"players": len(pall), "qualified": len(pl), "rows": len(rows), "minutes": total, "young": int(
        pall["age_category"].isin(["U17", "U20", "U23"]).sum()) if len(pall) else 0,
        "where": [{"name": k, "minutes": v} for k, v in mins.head(10).items()],
        "age": [{"name": k, "minutes": v} for k, v in age[age > 0].items()],
        "position": [{"name": k, "minutes": v} for k, v in pos[pos > 0].items()],
        "bySeason": [{"season": int(r.season_year), "goals": r.goals, "assists": r.assists} for r in sea.itertuples()],
        "insights": insights})


@app.get("/api/rankings")
def rankings(position: str = "Attacker", weights: Optional[str] = None, f: F = Depends()):
    if position not in POSITION_KPIS:
        raise HTTPException(400, f"position must be one of {list(POSITION_KPIS)}")
    rows, pall, pl = f.apply()
    group = pl[pl["position"] == position] if len(pl) else pl
    return J({"position": position, "count": len(group), "minMinutes": f.min_minutes,
              "rows": rank_group(group, position, json.loads(weights) if weights else None)})


@app.get("/api/players")
def players(f: F = Depends()):
    _, pall, _ = f.apply()
    return J([
        {
            "id": int(r["api_player_id"]),
            "name": r["player_name"],
            "position": r["position"],
            "photo_url": r.get("photo_url"),
            "logo_url": r.get("logo_url"),
        }
        for _, r in pall.sort_values("player_name").iterrows()
    ] if len(pall) else [])


@app.get("/api/players/{pid}")
def player(pid: int, compare: Optional[str] = None, f: F = Depends()):
    rows, pall, pl = f.apply()
    if not len(pall) or pid not in set(pall["api_player_id"]):
        raise HTTPException(404, "Player not in the current selection")
    me = pall[pall["api_player_id"] == pid].iloc[0]
    mine = rows[rows["api_player_id"] == pid].copy()

    cols = [
        "season_label",
        "club_name",
        "logo_url",
        "competition_name",
        "position_name",
        "minutes",
        "appearances",
        "lineups",
        "rating",
        "goals",
        "assists"
    ]
    d = mine[mine["rating"].notna() & (mine["minutes"].fillna(0) > 0)].assign(w=lambda x: x["rating"] * x["minutes"])
    d = d.groupby("season_year").agg(w=("w", "sum"), m=("minutes", "sum")).reset_index()
    d = d[d["m"] >= 225].assign(rating=lambda x: x["w"] / x["m"])
    radar, note = [], None
    pos = me["position"]
    if pos in POSITION_KPIS:
        peers = pl[pl["position"] == pos]
        if pid not in set(peers["api_player_id"]):
            peers = pd.concat([peers, pall[pall["api_player_id"] == pid]])
            note = "This player is below the minimum minutes: shown for information, not ranked fairly."
        pct = percentiles(peers, POSITION_KPIS[pos])
        ids = [pid] + [int(x) for x in (compare.split(",") if compare else []) if int(x) in set(peers["api_player_id"])][:3]
        ix = {i: peers.index[peers["api_player_id"] == i][0] for i in ids}
        for c, lab, _ in POSITION_KPIS[pos]:
            radar.append({"kpi": lab, "median": peers[c].median(), "value": peers.at[ix[pid], c],
                          **{str(i): pct.at[ix[i], c] for i in ids}})
        names = {str(i): peers.at[ix[i], "player_name"] for i in ids}
    else:
        names = {}
    return J({"id": pid, "name": me["player_name"], "position": pos, "age": me["age"], "club": me["club"],
              "photo_url": me.get("photo_url"), "logo_url": me.get("logo_url"),
              "minutes": me["minutes"], "rating": me["rating"], "peers": len(peers) if pos in POSITION_KPIS else 0,
              "note": note, "names": names, "radar": radar,
              "seasons": mine.sort_values(["season_year", "minutes"], ascending=[True, False])[cols].to_dict("records"),
              "development": [{"season": int(r.season_year), "rating": r.rating} for r in d.itertuples()]})


@app.get("/api/quality")
def quality(f: F = Depends()):
    rows, pall, _ = f.apply()
    _, _, audit, rej, source = data.load()
    missing = data.missingness()
    played = rows[rows["minutes"].fillna(0) > 0]
    fill = (played[USED].notna().mean() * 100).sort_values()
    sus = pall[pall["gk_suspect"]]["player_name"].tolist() if len(pall) else []
    return J({"source": source, "completeness": [{"measure": k, "pct": v} for k, v in fill.items()],
              "rejected": rej.to_dict("records"), "missingness": missing.to_dict("records"),
              "goalkeeperGaps": sus,
              "runs": audit[["run_id", "step", "status", "finished_at", "rows_read", "rows_loaded", "rows_rejected", "message"]].to_dict("records")})


# Import after F and the API routes are defined to avoid a circular import.
from .matplotlib_dashboard import router as matplotlib_router
app.include_router(matplotlib_router)
