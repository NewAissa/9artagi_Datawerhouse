"""9ARTAGI scoring engine.

Aggregates competition-level player records without treating missing statistics
as zero. Per-90 rates use only records where both the metric and minutes exist.
Coverage metadata accompanies every aggregated metric.
"""
import numpy as np
import pandas as pd


POSITION_KPIS = {
    "Attacker": [
        ("goals_p90", "Goals per 90", True),
        ("assists_p90", "Assists per 90", True),
        ("shots_p90", "Shots per 90", True),
        ("dribble_success_pct", "Dribble success %", True),
        ("rating", "Average rating", True),
    ],
    "Midfielder": [
        ("key_passes_p90", "Key passes per 90", True),
        ("assists_p90", "Assists per 90", True),
        ("defensive_actions_p90", "Tackles + interceptions per 90", True),
        ("duels_won_pct", "Duels won %", True),
        ("rating", "Average rating", True),
    ],
    "Defender": [
        ("defensive_actions_p90", "Tackles + interceptions per 90", True),
        ("interceptions_p90", "Interceptions per 90", True),
        ("tackles_p90", "Tackles per 90", True),
        ("duels_won_pct", "Duels won %", True),
        ("rating", "Average rating", True),
    ],
    "Goalkeeper": [
        ("saves_p90", "Saves per 90", True),
        ("save_pct", "Save % (approx.)", True),
        ("conceded_p90", "Goals conceded per 90", False),
        ("rating", "Average rating", True),
    ],
}

SUM_COLS = [
    "minutes", "goals", "assists", "shots_total", "shots_on", "passes_key",
    "tackles", "interceptions", "duels_total", "duels_won",
    "dribbles_attempts", "dribbles_success", "saves", "goals_conceded",
]

TEXT_COLS = {
    "player_name", "birth_date", "season_label", "club_name",
    "competition_name", "competition_country", "position_name", "age_category",
    "photo_url", "logo_url",
}

# Aggregated count metrics and their per-90 output names.
PER90_METRICS = {
    "goals": "goals_p90",
    "assists": "assists_p90",
    "shots_total": "shots_p90",
    "passes_key": "key_passes_p90",
    "tackles": "tackles_p90",
    "interceptions": "interceptions_p90",
    "saves": "saves_p90",
    "goals_conceded": "conceded_p90",
}


def _paired_sums(rows, columns):
    """Sum columns only on rows where every required column is present."""
    valid = rows[list(columns)].notna().all(axis=1)
    selected = rows.loc[valid]
    return selected.groupby("api_player_id")[list(columns)].sum(min_count=1)


def _per90(rows, metric):
    """Metric per 90, using only rows with known metric and positive known minutes."""
    valid = (
        rows[metric].notna()
        & rows["minutes"].notna()
        & (rows["minutes"] > 0)
    )
    selected = rows.loc[valid]
    numerator = selected.groupby("api_player_id")[metric].sum(min_count=1)
    denominator = selected.groupby("api_player_id")["minutes"].sum(min_count=1)
    return numerator * 90 / denominator.replace(0, np.nan)


def _ratio_percent(rows, numerator_col, denominator_col):
    """Percentage from paired known values; missing components are never zero."""
    paired = _paired_sums(rows, [numerator_col, denominator_col])
    if paired.empty:
        return pd.Series(dtype=float)
    denominator = paired[denominator_col].where(paired[denominator_col] > 0)
    return 100 * paired[numerator_col] / denominator


def aggregate(rows):
    """One row per player, with metric-specific rates and coverage metadata."""
    if rows.empty:
        return pd.DataFrame()

    rows = rows.copy()

    required = set(SUM_COLS + [
        "api_player_id", "season_year", "rating", "player_name",
        "position_name", "club_name", "age_at_season_start", "age_category",
    ])
    missing_columns = sorted(required - set(rows.columns))
    if missing_columns:
        raise ValueError(
            "Cannot aggregate KPI data; required columns are missing: "
            + ", ".join(missing_columns)
        )

    rows["m"] = rows["minutes"].fillna(0)
    valid_rating = rows["rating"].notna() & rows["minutes"].notna() & (rows["minutes"] > 0)
    rows["rw"] = (rows["rating"] * rows["minutes"]).where(valid_rating)
    rows["rm"] = rows["minutes"].where(valid_rating)

    grouped = rows.groupby("api_player_id", sort=True)
    out = grouped[SUM_COLS].sum(min_count=1)

    # Weighted rating uses only records with both rating and positive minutes.
    rating_num = rows.groupby("api_player_id")["rw"].sum(min_count=1)
    rating_den = rows.groupby("api_player_id")["rm"].sum(min_count=1)
    out["rating"] = rating_num / rating_den.replace(0, np.nan)

    out["seasons"] = grouped["season_year"].nunique()

    biggest = (
        rows.sort_values(["m", "season_year"], ascending=False)
        .drop_duplicates("api_player_id")
        .set_index("api_player_id")
    )
    latest = (
        rows.sort_values(["season_year", "m"], ascending=False)
        .drop_duplicates("api_player_id")
        .set_index("api_player_id")
    )

    out["player_name"] = biggest["player_name"]
    out["position"] = biggest["position_name"]
    out["club"] = latest["club_name"]
    out["age"] = latest["age_at_season_start"]
    out["age_category"] = latest["age_category"]

    # Descriptive image metadata from the latest player-season record.
    out["photo_url"] = latest["photo_url"]
    out["logo_url"] = latest["logo_url"]

    # Every individual per-90 rate uses its own known metric/minutes pairs.
    for metric, output_col in PER90_METRICS.items():
        out[output_col] = _per90(rows, metric).reindex(out.index)

    # Combined defensive actions require BOTH components on the same record.
    defensive = _paired_sums(rows, ["tackles", "interceptions"])
    defensive_minutes = (
        rows.loc[
            rows["tackles"].notna()
            & rows["interceptions"].notna()
            & rows["minutes"].notna()
            & (rows["minutes"] > 0)
        ]
        .groupby("api_player_id")["minutes"]
        .sum(min_count=1)
    )
    defensive_total = defensive.sum(axis=1, min_count=2)
    out["defensive_actions_p90"] = (
        defensive_total * 90 / defensive_minutes.replace(0, np.nan)
    ).reindex(out.index)

    # Percentages use only records where both sides of the ratio are known.
    out["duels_won_pct"] = _ratio_percent(rows, "duels_won", "duels_total").reindex(out.index)
    out["dribble_success_pct"] = _ratio_percent(
        rows, "dribbles_success", "dribbles_attempts"
    ).reindex(out.index)

    # Approximate save percentage: both saves and goals conceded must be known.
    keeper_pairs = _paired_sums(rows, ["saves", "goals_conceded"])
    keeper_faced = keeper_pairs["saves"] + keeper_pairs["goals_conceded"]
    keeper_faced = keeper_faced.where(keeper_faced > 0)
    out["save_pct"] = (
        100 * keeper_pairs["saves"] / keeper_faced
    ).reindex(out.index)

    # Only flag a suspicious goalkeeper record when both fields are complete
    # across the player's selected records. Partial coverage is not evidence of zero.
    total_records = grouped.size()
    saves_coverage = grouped["saves"].count()
    conceded_coverage = grouped["goals_conceded"].count()
    complete_keeper_fields = (
        (saves_coverage == total_records)
        & (conceded_coverage == total_records)
    )
    out["gk_suspect"] = (
        complete_keeper_fields.reindex(out.index).fillna(False)
        & (out["goals_conceded"] == 0)
        & (out["saves"] > 0)
        & (out["minutes"] >= 900)
    )
    out.loc[out["gk_suspect"], ["conceded_p90", "save_pct"]] = np.nan

    # Per-player metric coverage. All counts refer to competition-level rows.
    coverage_by_player = {}

    composite_definitions = {
        "defensive_actions": (("tackles", "interceptions"), True),
        "duels_won_pct": (("duels_won", "duels_total"), False),
        "dribble_success_pct": (("dribbles_success", "dribbles_attempts"), False),
        "save_pct": (("saves", "goals_conceded"), False),
    }

    for player_id, player_rows in grouped:
        total = int(len(player_rows))
        metrics = {}

        for metric in SUM_COLS:
            known_mask = player_rows[metric].notna()
            known = int(known_mask.sum())

            rate_mask = (
                known_mask
                & player_rows["minutes"].notna()
                & (player_rows["minutes"] > 0)
            )
            rate_minutes = player_rows.loc[rate_mask, "minutes"].sum(min_count=1)

            metrics[metric] = {
                "available_records": known,
                "rate_records": int(rate_mask.sum()),
                "effective_records": int(rate_mask.sum()) if metric in PER90_METRICS else known,
                "total_records": total,
                "coverage_pct": round(100 * known / total, 2) if total else None,
                "rate_coverage_pct": (
                    round(100 * int(rate_mask.sum()) / total, 2) if total else None
                ),
                "known_minutes": (
                    float(rate_minutes) if pd.notna(rate_minutes) else None
                ),
            }

        # Rating requires both a rating and positive known minutes.
        rating_mask = (
            player_rows["rating"].notna()
            & player_rows["minutes"].notna()
            & (player_rows["minutes"] > 0)
        )
        rating_minutes = player_rows.loc[rating_mask, "minutes"].sum(min_count=1)
        rating_count = int(rating_mask.sum())

        metrics["rating"] = {
            "available_records": int(player_rows["rating"].notna().sum()),
            "rate_records": rating_count,
            "effective_records": rating_count,
            "total_records": total,
            "coverage_pct": round(
                100 * int(player_rows["rating"].notna().sum()) / total, 2
            ) if total else None,
            "rate_coverage_pct": round(100 * rating_count / total, 2) if total else None,
            "known_minutes": float(rating_minutes) if pd.notna(rating_minutes) else None,
        }

        # Exact paired-row coverage for composite KPIs.
        for output_name, (components, requires_minutes) in composite_definitions.items():
            valid_mask = player_rows[list(components)].notna().all(axis=1)

            if requires_minutes:
                valid_mask &= (
                    player_rows["minutes"].notna()
                    & (player_rows["minutes"] > 0)
                )

            paired_count = int(valid_mask.sum())
            paired_minutes = player_rows.loc[
                valid_mask & player_rows["minutes"].notna(), "minutes"
            ].sum(min_count=1)

            metrics[output_name] = {
                "available_records": paired_count,
                "rate_records": paired_count if requires_minutes else None,
                "effective_records": paired_count,
                "total_records": total,
                "coverage_pct": round(100 * paired_count / total, 2) if total else None,
                "known_minutes": (
                    float(paired_minutes) if pd.notna(paired_minutes) else None
                ),
                "components": list(components),
            }

        coverage_by_player[player_id] = metrics

    out["coverage"] = pd.Series(coverage_by_player).reindex(out.index)

    return out.reset_index()


def percentiles(group, kpis):
    """Percentile of each player inside the group (100 = best, direction-aware)."""
    pct = pd.DataFrame(index=group.index)
    for col, _, higher_is_better in kpis:
        values = group[col]
        count = values.notna().sum()
        if count == 0:
            pct[col] = np.nan
            continue
        ranks = values.rank(method="average")
        pct[col] = (
            ranks / count * 100
            if higher_is_better
            else (count - ranks + 1) / count * 100
        )
    return pct


def confidence(minutes, available, total):
    """Confidence based on playing time and available position-specific KPIs."""
    minutes = float(minutes) if pd.notna(minutes) else 0.0
    level = 2 if minutes >= 1800 else 1 if minutes >= 900 else 0
    if total and available / total < 0.6:
        level = max(level - 1, 0)
    return ["Low", "Medium", "High"][level]


def prepare(kpi: pd.DataFrame) -> pd.DataFrame:
    kpi = kpi.copy()
    # Older CSV snapshots may not contain image metadata.
    for col in ("photo_url", "logo_url"):
        if col not in kpi.columns:
            kpi[col] = None
    for col in kpi.columns:
        if col not in TEXT_COLS:
            kpi[col] = pd.to_numeric(kpi[col], errors="coerce")
    kpi["position_name"] = kpi["position_name"].replace({"Forward": "Attacker"})
    return kpi


def rank_group(group: pd.DataFrame, position: str, weights: dict | None = None) -> list[dict]:
    """Ranking rows with explicit KPI coverage; missing values remain missing."""
    kpis = POSITION_KPIS[position]
    if group.empty:
        return []

    weight_series = pd.Series({
        col: float((weights or {}).get(col, 1.0))
        for col, _, _ in kpis
    })

    pct = percentiles(group, kpis)
    available = pct.notna()
    denominator = (available * weight_series).sum(axis=1)
    score = (
        (pct.fillna(0) * weight_series).sum(axis=1)
        / denominator.replace(0, np.nan)
    )
    score[available.sum(axis=1) < 2] = np.nan

    output = []
    for idx, row in group.iterrows():
        ranked = sorted(
            [
                (pct.at[idx, col], label, row[col])
                for col, label, _ in kpis
                if pd.notna(pct.at[idx, col])
            ],
            reverse=True,
        )

        why = "; ".join(
            f"{label} {value:.2f} (P{percentile:.0f})"
            for percentile, label, value in ranked[:2]
            if percentile >= 70
        )

        available_count = int(available.loc[idx].sum())
        total_kpis = len(kpis)
        missing_count = total_kpis - available_count

        limits = (
            [f"limited KPI coverage ({available_count}/{total_kpis})"]
            if missing_count else []
        )
        minutes = float(row["minutes"]) if pd.notna(row["minutes"]) else 0.0
        if minutes < 900:
            limits.append("small sample")
        if row.get("gk_suspect", False):
            limits.append("goal-conceded data requires verification")

        player_coverage = row.get("coverage", {})
        kpi_coverage = {}
        for col, _, _ in kpis:
            metric_name = {
                "goals_p90": "goals",
                "assists_p90": "assists",
                "shots_p90": "shots_total",
                "key_passes_p90": "passes_key",
                "defensive_actions_p90": "defensive_actions",
                "interceptions_p90": "interceptions",
                "tackles_p90": "tackles",
                "saves_p90": "saves",
                "conceded_p90": "goals_conceded",
                "duels_won_pct": "duels_won_pct",
                "dribble_success_pct": "dribble_success_pct",
                "save_pct": "save_pct",
                "rating": "rating",
            }.get(col)

            if metric_name and metric_name in player_coverage:
                kpi_coverage[col] = player_coverage[metric_name]


        output.append({
            "id": int(row["api_player_id"]),
            "name": row["player_name"],
            "age": row["age"],
            "club": row["club"],
            "minutes": row["minutes"],
            "score": score.at[idx],
            "confidence": confidence(minutes, available_count, total_kpis),
            "why": why or "no KPI above the 70th percentile",
            "limits": limits,
            "kpis": {col: row[col] for col, _, _ in kpis},
            "coverage": kpi_coverage,
            "photo_url": row.get("photo_url"),
            "logo_url": row.get("logo_url"),
        })

    output.sort(
        key=lambda item: (
            pd.isna(item["score"]),
            -(item["score"] if pd.notna(item["score"]) else 0),
        )
    )
    return output
