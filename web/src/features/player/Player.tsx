
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { useApi } from "../../core/useApi";
import { season } from "../../core/format";
import { Value } from "../../components/Value";
import { Select } from "../../components/Select";
import { Kpi, Panel, Status, chartTip } from "../../components/ui";

const COLORS = ["var(--red)", "var(--ink-2)", "#8A8578", "#E58A99"];

type PlayerListItem = {
  id: number;
  name: string;
  position: string;
  photo_url?: string | null;
  logo_url?: string | null;
};

export function Player() {
  const [sp, setSp] = useSearchParams();

  const { data: list } = useApi<PlayerListItem[]>("/api/players");

  const id = Number(sp.get("id")) || list?.[0]?.id;

  const [cmp, setCmp] = useState<number[]>([]);

  useEffect(() => setCmp([]), [id]);

  const ready = !!list?.some((p) => p.id === id);

  const {
    data: d,
    err,
    loading,
  } = useApi<any>(`/api/players/${id}`, `&compare=${cmp.join(",")}`, ready);

  const same =
    list?.filter((p) => d && p.position === d.position && p.id !== id) ?? [];

  const playerOptions =
    list?.map((p) => ({
      value: p.id,
      label: `${p.name} (${p.position})`,
    })) ?? [];

  if (list && !list.length) {
    return <Status loading={false} err={null} empty />;
  }

  return (
    <>
      {/* PLAYER SELECTOR */}
      <div className="picker">
        <Select<number>
          label="Player"
          value={id}
          options={playerOptions}
          onChange={(value) => setSp({ id: String(value) })}
        />
      </div>

      {(!ready || !d || err || loading) && (
        <Status loading={loading || !ready} err={err} />
      )}

      {ready && d && !err && d.name && (
        <>
          {/* PLAYER PROFILE */}
          <div className="player-profile">
            {d.photo_url ? (
              <img
                className="player-profile-photo"
                src={d.photo_url}
                alt={`${d.name} player portrait`}
                loading="lazy"
              />
            ) : (
              <div className="player-profile-placeholder" aria-hidden="true">
                {d.name?.slice(0, 1)}
              </div>
            )}

            <div className="player-profile-info">
              <h2>{d.name}</h2>
              <p>
                {d.position} · {d.club}
              </p>
            </div>

            {d.logo_url && (
              <img
                className="player-profile-logo"
                src={d.logo_url}
                alt={`${d.club} logo`}
                loading="lazy"
              />
            )}
          </div>

          {/* KPIs */}
          <div className="kpis">
            <Kpi label="Main position" text={d.position} hint={d.club ?? ""} />

            <Kpi
              label="Age (latest season)"
              v={d.age}
              hint="At season start"
            />

            <Kpi
              label="Minutes (selection)"
              v={d.minutes}
              hint="Summed over the selected seasons"
            />

            <Kpi
              label="Average rating"
              v={d.rating}
              d={2}
              hint="Minutes-weighted"
            />

            <Kpi
              label="Peers compared"
              v={d.peers}
              hint={`Same position, ${d.position}`}
            />
          </div>

          {d.note && <p className="warn">{d.note}</p>}

          <div className="grid2">
            {/* PLAYER RADAR ANALYSIS */}
            <Panel
              title="Percentile against peers"
              note="Each axis shows the player's percentile within the same-position group (50 = typical). Only available KPIs are plotted."
            >
              {d.radar.length ? (
                <>
                  <div style={{ height: 320 }}>
                    <ResponsiveContainer>
                      <RadarChart data={d.radar} outerRadius="72%">
                        <PolarGrid stroke="var(--line)" />

                        <PolarAngleAxis
                          dataKey="kpi"
                          tick={{
                            fill: "var(--text)",
                            fontSize: 11,
                          }}
                        />

                        <PolarRadiusAxis
                          domain={[0, 100]}
                          tick={false}
                          axisLine={false}
                        />

                        {Object.entries(d.names).map(([k, n], i) => (
                          <Radar
                            key={k}
                            name={n as string}
                            dataKey={k}
                            stroke={COLORS[i]}
                            fill={COLORS[i]}
                            fillOpacity={i ? 0.08 : 0.3}
                            strokeWidth={2}
                          />
                        ))}

                        <Tooltip
                          {...chartTip}
                          formatter={(v: number) => v?.toFixed(0)}
                        />

                        <Legend />
                      </RadarChart>
                    </ResponsiveContainer>
                  </div>

                  {/* PLAYER COMPARISON: PHOTO ABOVE NAME */}
                  <div
                    className="cmp"
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "flex-start",
                      gap: 10,
                    }}
                  >
                    <span
                      className="muted"
                      style={{
                        flexBasis: "100%",
                        marginBottom: 2,
                      }}
                    >
                      Compare with (max 3):
                    </span>

                    {same.map((p) => {
                      const selected = cmp.includes(p.id);

                      return (
                        <button
                          key={p.id}
                          type="button"
                          className={`chip ${selected ? "on" : ""}`}
                          aria-pressed={selected}
                          aria-label={`Compare with ${p.name}`}
                          onClick={() =>
                            setCmp((c) =>
                              c.includes(p.id)
                                ? c.filter((x) => x !== p.id)
                                : c.length < 3
                                  ? [...c, p.id]
                                  : c,
                            )
                          }
                          style={{
                            display: "flex",
                            flexDirection: "column",
                            alignItems: "center",
                            justifyContent: "center",
                            gap: 7,
                            minWidth: 82,
                            minHeight: 92,
                            padding: "9px 10px",
                            whiteSpace: "normal",
                          }}
                        >
                          {p.photo_url ? (
                            <img
                              src={p.photo_url}
                              alt={`${p.name} portrait`}
                              loading="lazy"
                              onError={(e) => {
                                e.currentTarget.style.display = "none";
                                const fallback =
                                  e.currentTarget.nextElementSibling as HTMLElement;
                                if (fallback) {
                                  fallback.style.display = "grid";
                                }
                              }}
                              style={{
                                width: 46,
                                height: 46,
                                borderRadius: "50%",
                                objectFit: "cover",
                                background: "var(--line)",
                                border: selected
                                  ? "2px solid var(--red)"
                                  : "2px solid var(--line)",
                              }}
                            />
                          ) : null}

                          <span
                            aria-hidden="true"
                            style={{
                              display: p.photo_url ? "none" : "grid",
                              width: 46,
                              height: 46,
                              borderRadius: "50%",
                              placeItems: "center",
                              background: "var(--line)",
                              color: "var(--text)",
                              fontWeight: 700,
                              border: selected
                                ? "2px solid var(--red)"
                                : "2px solid var(--line)",
                            }}
                          >
                            {p.name.slice(0, 1).toUpperCase()}
                          </span>

                          <span
                            style={{
                              display: "block",
                              maxWidth: 105,
                              textAlign: "center",
                              lineHeight: 1.25,
                              fontSize: 12,
                              overflowWrap: "anywhere",
                            }}
                          >
                            {p.name}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </>
              ) : (
                <p className="muted">No KPI set for this position.</p>
              )}
            </Panel>

            {/* PLAYER DEVELOPMENT */}
            <Panel
              title="Development: rating per season"
              note="Minutes-weighted rating, seasons with at least 225 minutes."
            >
              {d.development.length < 2 ? (
                <p className="muted">
                  Not enough seasons with 225+ minutes and a rating to draw a
                  line.
                </p>
              ) : (
                <div style={{ height: 320 }}>
                  <ResponsiveContainer>
                    <LineChart data={d.development}>
                      <CartesianGrid stroke="var(--line)" vertical={false} />

                      <XAxis
                        dataKey="season"
                        tickFormatter={season}
                        stroke="var(--muted)"
                      />

                      <YAxis domain={["auto", "auto"]} stroke="var(--muted)" />

                      <Tooltip {...chartTip} labelFormatter={season} />

                      <Line
                        dataKey="rating"
                        name="Rating"
                        stroke="var(--red)"
                        strokeWidth={3}
                        dot={{
                          r: 5,
                          fill: "var(--red)",
                        }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Panel>
          </div>

          {/* SEASON HISTORY */}
          {(() => {
            const complete = d.seasons.filter(
              (r: any) =>
                ["minutes", "appearances", "lineups", "goals"].every(
                  (c) => r[c] != null,
                ) &&
                r.minutes > 0 &&
                r.appearances > 0,
            );

            return (
              <Panel
                title="Season history"
                note={`${complete.length} of ${d.seasons.length} records have complete data and playing time. The others are not shown here.`}
                wide
              >
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Season</th>
                        <th>Club</th>
                        <th>Competition</th>
                        <th>Position</th>
                        <th>Minutes</th>
                        <th>Minutes per match</th>
                        <th>Start rate</th>
                        <th>Goals</th>
                        <th>Goals per 90</th>
                      </tr>
                    </thead>

                    <tbody>
                      {complete.map((r: any, i: number) => (
                        <tr key={i}>
                          <td>{r.season_label}</td>

                          {/* CLUB LOGO + CLUB NAME */}
                          <td>
                            <span
                              style={{
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 9,
                                minWidth: 0,
                              }}
                            >
                              {r.logo_url ? (
                                <img
                                  src={r.logo_url}
                                  alt={`${r.club_name} logo`}
                                  title={r.club_name}
                                  loading="lazy"
                                  onError={(e) => {
                                    e.currentTarget.style.display = "none";
                                    const fallback =
                                      e.currentTarget.nextElementSibling as HTMLElement;
                                    if (fallback) {
                                      fallback.style.display = "inline-grid";
                                    }
                                  }}
                                  style={{
                                    width: 27,
                                    height: 27,
                                    objectFit: "contain",
                                    flexShrink: 0,
                                  }}
                                />
                              ) : null}

                              <span
                                aria-hidden="true"
                                style={{
                                  display: r.logo_url ? "none" : "inline-grid",
                                  width: 27,
                                  height: 27,
                                  borderRadius: "50%",
                                  placeItems: "center",
                                  background: "var(--line)",
                                  color: "var(--muted)",
                                  fontSize: 11,
                                  flexShrink: 0,
                                }}
                              >
                                {String(r.club_name ?? "?")
                                  .slice(0, 1)
                                  .toUpperCase()}
                              </span>

                              <span>{r.club_name}</span>
                            </span>
                          </td>

                          <td>{r.competition_name}</td>
                          <td>{r.position_name}</td>

                          <td>
                            <Value v={r.minutes} />
                          </td>

                          <td>
                            <Value v={r.minutes / r.appearances} />
                          </td>

                          <td>
                            <Value
                              v={(100 * r.lineups) / r.appearances}
                              suffix="%"
                            />
                          </td>

                          <td>
                            <Value v={r.goals} />
                          </td>

                          <td>
                            <Value v={(r.goals * 90) / r.minutes} digits={2} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
            );
          })()}
        </>
      )}
    </>
  );
}
