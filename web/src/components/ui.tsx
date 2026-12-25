import type { ReactNode } from "react";
import { Value } from "./Value";

export const Panel = ({ title, note, children, wide }: { title: string; note?: string; children: ReactNode; wide?: boolean }) => (
  <section className={`panel ${wide ? "wide" : ""}`}><h2>{title}</h2>{children}{note && <p className="muted note">{note}</p>}</section>);

export const Kpi = ({ label, v, hint, d = 0, text }: { label: string; v?: number | null; hint: string; d?: number; text?: string }) => (
  <article className="kpi" title={hint}>
    <p className="kpi-label">{label}</p>
    <p className={`kpi-value ${text ? "txt" : ""}`}>{text ?? <Value v={v ?? null} digits={d} />}</p>
    <p className="kpi-hint">{hint}</p>
  </article>);

export const Status = ({ loading, err, empty }: { loading: boolean; err: string | null; empty?: boolean }) =>
  err ? <section className="panel"><h2>Something went wrong</h2><p className="muted">{err}. Check that the API is running on port 8000.</p></section>
  : loading ? <div className="skeleton" aria-busy="true" />
  : empty ? <section className="panel"><h2>No data for these filters</h2><p className="muted">Widen the seasons, countries or age categories, or lower the minimum minutes.</p></section> : null;

export const chartTip = { contentStyle: { background: "var(--surface-solid)", border: "1px solid var(--line)", color: "var(--text)" }, cursor: { fill: "var(--glow)" } };
