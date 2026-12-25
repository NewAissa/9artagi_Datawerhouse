import { useState } from "react";
import {
  Bar, BarChart, Brush, CartesianGrid, Cell, Legend,
  Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis
} from "recharts";
import { useApi } from "../../core/useApi";
import { useFilters } from "../../core/filters";
import { Panel, Status, chartTip } from "../../components/ui";

type Breakdown = { name: string; minutes: number };
type SeasonRow = { season: string | number; goals: number | null; assists: number | null };

function downloadCsv(filename: string, sections: { name: string; rows: Record<string, unknown>[] }[]) {
  const lines: string[] = [];

  for (const section of sections) {
    if (!section.rows.length) continue;

    lines.push(section.name);
    const headers = Object.keys(section.rows[0]);
    lines.push(headers.join(","));

    for (const row of section.rows) {
      lines.push(headers.map(h => {
        const value = row[h] ?? "";
        return `"${String(value).replace(/"/g, '""')}"`;
      }).join(","));
    }

    lines.push("");
  }

  const blob = new Blob(["\uFEFF" + lines.join("\r\n")], {
    type: "text/csv;charset=utf-8;"
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function BreakdownChart({
  title,
  note,
  rows,
  selected,
  onSelect
}: {
  title: string;
  note?: string;
  rows: Breakdown[];
  selected: string | null;
  onSelect: (name: string) => void;
}) {
  return (
    <Panel title={title} note={note}>
      {rows.length ? (
        <div style={{ height: Math.max(230, rows.length * 38) }}>
          <ResponsiveContainer>
            <BarChart data={rows} layout="vertical" margin={{ left: 12, right: 20 }}>
              <CartesianGrid stroke="var(--line)" horizontal={false} />
              <XAxis type="number" stroke="var(--muted)" />
              <YAxis
                type="category"
                dataKey="name"
                width={110}
                interval={0}
                stroke="var(--muted)"
              />
              <Tooltip
                {...chartTip}
                formatter={(v: number) => [`${v.toLocaleString()} min`, "Minutes"]}
              />
              <Bar
                dataKey="minutes"
                name="Minutes"
                radius={[0, 3, 3, 0]}
                onClick={(entry: Breakdown) => onSelect(entry.name)}
                cursor="pointer"
              >
                {rows.map((entry, index) => (
                  <Cell
                    key={`${entry.name}-${index}`}
                    fill={selected === entry.name ? "var(--ink-2)" : "var(--red)"}
                    opacity={selected && selected !== entry.name ? 0.4 : 1}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="muted">No reported data for this selection.</p>
      )}
      {selected && rows.some(r => r.name === selected) && (
        <p className="muted mpl-selection">
          Selected category: <strong>{selected}</strong>
          <button className="ghost" onClick={() => onSelect("")}>Clear selection</button>
        </p>
      )}
    </Panel>
  );
}

export function MatplotlibDashboard() {
  const { qs, meta } = useFilters();
  const { data: d, err, loading } = useApi<any>("/api/overview");
  const [refresh, setRefresh] = useState(0);
  const [selectedAge, setSelectedAge] = useState<string | null>(null);
  const [selectedPosition, setSelectedPosition] = useState<string | null>(null);
  const [selectedCountry, setSelectedCountry] = useState<string | null>(null);

  const chartUrl =
    `/api/matplotlib/overview.svg?${qs}&refresh=${refresh}`;

  const clearOrSelect = (setter: (value: string | null) => void) =>
    (value: string) => setter(value || null);

  const exportData = () => {
    if (!d) return;

    downloadCsv("9artagi-analytics.csv", [
      { name: "Seasonal statistics", rows: d.bySeason ?? [] },
      { name: "Minutes by age category", rows: d.age ?? [] },
      { name: "Minutes by position", rows: d.position ?? [] },
      { name: "Minutes by country", rows: d.where ?? [] }
    ]);
  };

  return (
    <>
      <Panel
        title="Matplotlib Analytics"
        wide
        note="Python-generated statistical visualizations from the PostgreSQL data warehouse, synchronized with global filters."
      >
        <div className="mpl-toolbar">
          <span className="muted">
            Source: {meta?.source ?? "Loading warehouse source..."}
          </span>
          <div className="mpl-actions">
            <button className="ghost" onClick={() => setRefresh(Date.now())}>
              Refresh charts
            </button>
            <a className="ghost mpl-link" href={chartUrl} download="9artagi-matplotlib.svg">
              Export SVG
            </a>
          </div>
        </div>

        <div className="mpl-frame">
          <img
            src={chartUrl}
            alt="9ARTAGI Matplotlib statistical dashboard"
          />
        </div>

        <p className="muted note">
          Matplotlib generates these SVG charts on the server. Interactive
          exploration is provided by the Recharts visualizations below.
        </p>
      </Panel>

      <div className="mpl-toolbar mpl-interactive-heading">
        <div>
          <h2>Interactive Analytics</h2>
          <p className="muted">
            Explore the filtered warehouse data. Select chart categories and
            adjust the seasonal viewing range.
          </p>
        </div>
        <button className="ghost" onClick={exportData} disabled={!d}>
          Export filtered data CSV
        </button>
      </div>

      {loading || err || !d ? (
        <Status loading={loading} err={err} />
      ) : (
        <>
          <Panel
            title="Seasonal performance"
            wide
            note="Compare reported goals and assists across seasons. Drag the lower selection bar to zoom into a period."
          >
            {(d.bySeason ?? []).length ? (
              <div className="mpl-chart-large">
                <ResponsiveContainer>
                  <LineChart data={d.bySeason} margin={{ top: 12, right: 20, bottom: 8, left: 0 }}>
                    <CartesianGrid stroke="var(--line)" vertical={false} />
                    <XAxis dataKey="season" stroke="var(--muted)" />
                    <YAxis stroke="var(--muted)" />
                    <Tooltip {...chartTip} />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="goals"
                      name="Goals"
                      stroke="var(--red)"
                      strokeWidth={2.5}
                      connectNulls={false}
                      activeDot={{ r: 6 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="assists"
                      name="Assists"
                      stroke="var(--ink-2)"
                      strokeWidth={2.5}
                      connectNulls={false}
                      activeDot={{ r: 6 }}
                    />
                    <Brush dataKey="season" height={25} stroke="var(--red)" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="muted">No seasonal statistics available.</p>
            )}
            <p className="muted note">
              Missing values remain unavailable; they are not converted into zero.
            </p>
          </Panel>

          <div className="grid2">
            <BreakdownChart
              title="Playing time by age"
              note="Select an age category to highlight it."
              rows={d.age ?? []}
              selected={selectedAge}
              onSelect={clearOrSelect(setSelectedAge)}
            />
            <BreakdownChart
              title="Playing time by position"
              note="Explore the distribution of minutes across positions."
              rows={d.position ?? []}
              selected={selectedPosition}
              onSelect={clearOrSelect(setSelectedPosition)}
            />
            <BreakdownChart
              title="Playing time by country"
              note="Explore minutes recorded across competition countries."
              rows={d.where ?? []}
              selected={selectedCountry}
              onSelect={clearOrSelect(setSelectedCountry)}
            />
          </div>

          <p className="muted mpl-footer">
            Last successful ETL run: {meta?.lastSuccess ?? "Unknown"}.
            All charts use the current global filter selection.
          </p>
        </>
      )}
    </>
  );
}
