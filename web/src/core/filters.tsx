import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export interface Meta { source: string; lastSuccess: string | null; seasons: number[]; countries: string[]; ages: string[];
  kpis: Record<string, { key: string; label: string; higher: boolean }[]> }
interface Ctx { meta: Meta | null; seasons: number[]; countries: string[]; ages: string[]; minMinutes: number; qs: string;
  toggle(k: "seasons" | "countries" | "ages", v: string | number): void; setMin(v: number): void; reset(): void; active: number }
const C = createContext<Ctx>(null!);
export const useFilters = () => useContext(C);
const DEFAULT_MIN = 450;

export function FiltersProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [s, setS] = useState({ seasons: [] as number[], countries: [] as string[], ages: [] as string[] });
  const [minMinutes, setMin] = useState(DEFAULT_MIN);
  useEffect(() => { fetch("/api/meta").then(r => r.json()).then(setMeta).catch(() => setMeta(null)); }, []);
  const toggle: Ctx["toggle"] = (k, v) => setS(p => {
    const list = p[k] as (string | number)[];
    return { ...p, [k]: list.includes(v) ? list.filter(x => x !== v) : [...list, v] };
  });
  const value = useMemo<Ctx>(() => {
    const q = new URLSearchParams({ min_minutes: String(minMinutes) });
    if (s.seasons.length) q.set("seasons", s.seasons.join(","));
    if (s.countries.length) q.set("countries", s.countries.join("|"));
    if (s.ages.length) q.set("ages", s.ages.join(","));
    return { meta, ...s, minMinutes, qs: q.toString(), toggle, setMin,
      reset: () => { setS({ seasons: [], countries: [], ages: [] }); setMin(DEFAULT_MIN); },
      active: s.seasons.length + s.countries.length + s.ages.length + (minMinutes !== DEFAULT_MIN ? 1 : 0) };
  }, [meta, s, minMinutes]);
  return <C.Provider value={value}>{children}</C.Provider>;
}
