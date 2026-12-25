import { useMemo } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { useApi } from "../../core/useApi";
import { season } from "../../core/format";
import { useFilters } from "../../core/filters";
import { Kpi, Panel, Status, chartTip } from "../../components/ui";

type Breakdown = {
  name: string;
  minutes: number;
};

type RankedPlayer = {
  id: number;
  name: string;
  age: number | null;
  club: string | null;
  photo_url?: string | null;
  logo_url?: string | null;
  minutes: number;
  score: number | null;
  kpis: {
    goals_p90: number | null;
    assists_p90: number | null;
    rating: number | null;
  };
  goals_p90?: number;
};

// Custom Y-axis tick: player portrait and name sit on the same row as the bar.
function PlayerAxisTick({
  x,
  y,
  payload,
  players,
  onSelect,
}: {
  x?: number;
  y?: number;
  payload?: { value?: string | number };
  players: RankedPlayer[];
  onSelect: (id: number) => void;
}) {
  if (x == null || y == null) return null;

  const player = players.find(
    (item) => item.name === String(payload?.value ?? "")
  );
  const label = String(payload?.value ?? "");
  const clipId = `overview-player-avatar-${player?.id ?? "unknown"}`;

  return (
    <g
      transform={`translate(${x},${y})`}
      onClick={() => player && onSelect(player.id)}
      onKeyDown={(event) => {
        if (player && (event.key === "Enter" || event.key === " ")) {
          event.preventDefault();
          onSelect(player.id);
        }
      }}
      role={player ? "button" : undefined}
      tabIndex={player ? 0 : -1}
      aria-label={player ? `Open ${player.name} profile` : label}
      style={{ cursor: player ? "pointer" : "default", outline: "none" }}
    >
      {player?.photo_url ? (
        <>
          <defs>
            <clipPath id={clipId}>
              <circle cx={-127} cy={0} r={15} />
            </clipPath>
          </defs>
          <circle
            cx={-127}
            cy={0}
            r={15}
            fill="var(--line)"
          />
          <image
            href={player.photo_url}
            x={-142}
            y={-15}
            width={30}
            height={30}
            preserveAspectRatio="xMidYMid slice"
            clipPath={`url(#${clipId})`}
          />
        </>
      ) : (
        <>
          <circle cx={-127} cy={0} r={15} fill="var(--line)" />
          <text
            x={-127}
            y={4}
            textAnchor="middle"
            fontSize={11}
            fontWeight={700}
            fill="var(--text)"
          >
            {label.slice(0, 1).toUpperCase()}
          </text>
        </>
      )}

      <text
        x={-105}
        y={4}
        textAnchor="start"
        fill="var(--text)"
        fontSize={12}
        fontWeight={600}
      >
        {label.length > 15 ? `${label.slice(0, 14)}…` : label}
      </text>
    </g>
  );
}

// Existing horizontal bar chart used by the other overview panels.
const hbar = (rows: Breakdown[], color: string, h = 320) => (
  <div style={{ height: h, width: "100%" }}>
    <ResponsiveContainer>
      <BarChart
        data={[...rows].reverse()}
        layout="vertical"
        margin={{ left: 24, right: 20 }}
      >
        <CartesianGrid stroke="var(--line)" horizontal={false} />
        <XAxis
          type="number"
          stroke="var(--muted)"
          tickFormatter={(v) => Number(v).toLocaleString()}
        />
        <YAxis
          type="category"
          dataKey="name"
          width={110}
          interval={0}
          stroke="var(--muted)"
        />
        <Tooltip
          {...chartTip}
          formatter={(v: number) => [
            `${Number(v).toLocaleString()} min`,
            "Minutes",
          ]}
        />
        <Bar
          dataKey="minutes"
          fill={color}
          radius={[0, 2, 2, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  </div>
);

export function Overview() {
  const navigate = useNavigate();
  const { meta, minMinutes } = useFilters();

  // Main overview data.
  const { data: d, err, loading } = useApi<any>("/api/overview");

  // Rankings by playing position.
  const { data: attackers } = useApi<any>(
    "/api/rankings",
    "position=Attacker"
  );

  const { data: midfielders } = useApi<any>(
    "/api/rankings",
    "position=Midfielder"
  );

  const { data: defenders } = useApi<any>(
    "/api/rankings",
    "position=Defender"
  );

  const { data: goalkeepers } = useApi<any>(
    "/api/rankings",
    "position=Goalkeeper"
  );

  // Top 10 players by goals per 90, combining all positions.
  const topPlayers = useMemo(() => {
    const all: RankedPlayer[] = [
      ...(attackers?.rows ?? []),
      ...(midfielders?.rows ?? []),
      ...(defenders?.rows ?? []),
      ...(goalkeepers?.rows ?? []),
    ];

    const unique = new Map<number, RankedPlayer>();

    for (const player of all) {
      const goalsPer90 = player.kpis?.goals_p90;

      if (
        player.id != null &&
        goalsPer90 != null &&
        Number.isFinite(Number(goalsPer90))
      ) {
        unique.set(player.id, {
          ...player,
          goals_p90: Number(goalsPer90),
        });
      }
    }

    return Array.from(unique.values())
      .sort((a, b) => Number(b.goals_p90) - Number(a.goals_p90))
      .slice(0, 10);
  }, [attackers, midfielders, defenders, goalkeepers]);

  const rankingsLoading =
    !attackers || !midfielders || !defenders || !goalkeepers;

  // Loading / error / empty state.
  if (!d || err || loading || d.empty) {
    return (
      <Status
        loading={loading}
        err={err}
        empty={d?.empty}
      />
    );
  }

  return (
    <>
      {/* Key performance indicators */}
      <div className="kpis">
        <Kpi
          label="Players monitored"
          v={d.players}
          hint="Distinct players in the selection"
        />
        <Kpi
          label={`Players with ${minMinutes}+ min`}
          v={d.qualified}
          hint="Eligible for rates and rankings"
        />
        <Kpi
          label="Player-seasons"
          v={d.rows}
          hint="Rows in the fact table"
        />
        <Kpi
          label="Minutes covered"
          v={d.minutes}
          hint="Total minutes played in the selection"
        />
        <Kpi
          label="U23 or younger"
          v={d.young}
          hint="Players by age category, latest season"
        />
      </div>

      {/* Analytical observations */}
      <Panel
        title="Analytical observations"
        note={`Data: ${meta?.source ?? "Unknown"}. Last successful ETL run: ${
          meta?.lastSuccess?.slice(0, 16) ?? "unknown"
        }.`}
        wide
      >
        <ul className="insights">
          {(d.insights ?? []).map((i: any) => (
            <li key={i.text}>
              <span className={`badge ${i.kind}`}>{i.kind}</span>
              <div>
                <p>{i.text}</p>
                <p className="muted">
                  {i.metric} · {i.context} · {i.period} · {i.source}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </Panel>

      {/* Top 10 players: portrait + name aligned with each bar */}
      <Panel
        title="Top players · Goals per 90"
        note="Top ten players across all playing positions, ranked by reported goals per 90 minutes. Select a player portrait, name, or bar to open the player's profile."
        wide
      >
        {rankingsLoading ? (
          <p className="muted">Loading player rankings...</p>
        ) : topPlayers.length > 0 ? (
          <>
            <div style={{ height: 390, width: "100%" }}>
              <ResponsiveContainer>
                <BarChart
                  data={[...topPlayers].reverse()}
                  layout="vertical"
                  margin={{
                    top: 10,
                    right: 35,
                    bottom: 25,
                    left: 150,
                  }}
                >
                  <CartesianGrid
                    stroke="var(--line)"
                    horizontal={false}
                  />

                  <XAxis
                    type="number"
                    stroke="var(--muted)"
                    domain={[0, "auto"]}
                    tickFormatter={(v) => Number(v).toFixed(2)}
                    label={{
                      value: "Goals per 90 minutes",
                      position: "insideBottom",
                      offset: -15,
                      fill: "var(--muted)",
                    }}
                  />

                  <YAxis
                    type="category"
                    dataKey="name"
                    width={150}
                    interval={0}
                    axisLine={false}
                    tickLine={false}
                    tick={
                      <PlayerAxisTick
                        players={topPlayers}
                        onSelect={(id) => navigate(`/player?id=${id}`)}
                      />
                    }
                  />

                  <Tooltip
                    {...chartTip}
                    formatter={(value: number) => [
                      Number(value).toFixed(3),
                      "Goals / 90",
                    ]}
                    labelFormatter={(label, payload) => {
                      const player = payload?.[0]?.payload as
                        | RankedPlayer
                        | undefined;

                      return player
                        ? `${label} · ${player.club ?? "Club unavailable"}`
                        : label;
                    }}
                  />

                  <Bar
                    dataKey="goals_p90"
                    name="Goals / 90"
                    fill="var(--red)"
                    radius={[0, 4, 4, 0]}
                    cursor="pointer"
                    onClick={(entry: any) => {
                      const playerId = entry?.payload?.id ?? entry?.id;

                      if (playerId != null) {
                        navigate(`/player?id=${playerId}`);
                      }
                    }}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <p className="muted">
              Showing {topPlayers.length} players with reported
              goals-per-90 data. Select a player portrait, name, or chart bar
              to inspect the player's profile.
            </p>
          </>
        ) : (
          <p className="muted">
            No reported goals-per-90 data for this selection.
          </p>
        )}
      </Panel>

      {/* Existing overview charts */}
      <div className="grid2">
        {/* Where the players play */}
        <Panel
          title="Where the players play"
          note="Minutes by competition country."
        >
          {hbar(d.where ?? [], "var(--red)")}
        </Panel>

        {/* Goals and assists by season */}
        <Panel
          title="Goals and assists by season"
          note="Blank values indicate unavailable source data; zero indicates a recorded zero."
        >
          <div style={{ height: 280, width: "100%" }}>
            <ResponsiveContainer>
              <BarChart data={d.bySeason ?? []}>
                <CartesianGrid
                  stroke="var(--line)"
                  vertical={false}
                />
                <XAxis
                  dataKey="season"
                  tickFormatter={season}
                  stroke="var(--muted)"
                />
                <YAxis stroke="var(--muted)" />
                <Tooltip
                  {...chartTip}
                  labelFormatter={season}
                />
                <Legend />
                <Bar
                  dataKey="goals"
                  name="Goals"
                  fill="var(--red)"
                  radius={[2, 2, 0, 0]}
                />
                <Bar
                  dataKey="assists"
                  name="Assists"
                  fill="var(--ink-2)"
                  radius={[2, 2, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        {/* Minutes by age category */}
        <Panel title="Minutes by age category">
          {hbar(d.age ?? [], "var(--ink-2)", 200)}
        </Panel>

        {/* Minutes by position */}
        <Panel title="Minutes by position">
          {hbar(d.position ?? [], "var(--burgundy-lt)", 200)}
        </Panel>
      </div>
    </>
  );
}
