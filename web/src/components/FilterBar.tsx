import { useState } from "react";
import { useFilters } from "../core/filters";
import { season } from "../core/format";

function Multi({ label, options, chosen, onToggle }: { label: string; options: string[]; chosen: string[]; onToggle(v: string): void }) {
  const [q, setQ] = useState("");
  return (
    <details className="dd">
      <summary>{label}{chosen.length ? ` (${chosen.length})` : ""}</summary>
      <div className="menu">
        <input type="search" placeholder="Search" value={q} onChange={e => setQ(e.target.value)} aria-label={`Search ${label}`} />
        {options.filter(o => o.toLowerCase().includes(q.toLowerCase())).map(o =>
          <label key={o}><input type="checkbox" checked={chosen.includes(o)} onChange={() => onToggle(o)} />{o}</label>)}
      </div>
    </details>);
}

export function FilterBar() {
  const f = useFilters();
  if (!f.meta) return <div className="filters muted">Connecting to the API…</div>;
  return (
    <section className="filters" aria-label="Filters">
      <div className="chips" role="group" aria-label="Seasons">
        {f.meta.seasons.map(y =>
          <button key={y} className={`chip ${f.seasons.includes(y) ? "on" : ""}`} aria-pressed={f.seasons.includes(y)} onClick={() => f.toggle("seasons", y)}>{season(y)}</button>)}
      </div>
      <div className="chips" role="group" aria-label="Age category">
        {f.meta.ages.map(a =>
          <button key={a} className={`chip ${f.ages.includes(a) ? "on" : ""}`} aria-pressed={f.ages.includes(a)} onClick={() => f.toggle("ages", a)}>{a}</button>)}
      </div>
      <Multi label="Competition country" options={f.meta.countries} chosen={f.countries} onToggle={v => f.toggle("countries", v)} />
      <label className="range" title="Small-sample rule: rates from few minutes are unreliable. 450 = 5 matches.">
        Minimum minutes {f.minMinutes}
        <input type="range" min={0} max={3000} step={50} value={f.minMinutes} onChange={e => f.setMin(+e.target.value)} />
      </label>
      <button className="ghost" onClick={f.reset} disabled={!f.active}>Clear filters{f.active ? ` (${f.active})` : ""}</button>
    </section>);
}
