import { useEffect, useRef, useState } from "react";

interface Opt<T> { value: T; label: string }
/** Searchable single-select in the platform style (replaces the browser's native <select>). */
export function Select<T extends string | number>({ label, value, options, onChange }:
  { label: string; value: T | undefined; options: Opt<T>[]; onChange(v: T): void }) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const away = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", away);
    return () => document.removeEventListener("mousedown", away);
  }, []);
  const current = options.find(o => o.value === value);
  return (
    <div className="sel" ref={ref} onKeyDown={e => e.key === "Escape" && setOpen(false)}>
      <span className="sel-label">{label}</span>
      <button type="button" className="sel-btn" aria-haspopup="listbox" aria-expanded={open} onClick={() => setOpen(o => !o)}>
        {current?.label ?? "Choose"}<i />
      </button>
      {open && (
        <div className="sel-menu" role="listbox" aria-label={label}>
          <input type="search" autoFocus placeholder="Search" value={q} onChange={e => setQ(e.target.value)} />
          {options.filter(o => o.label.toLowerCase().includes(q.toLowerCase())).map(o => (
            <button key={String(o.value)} type="button" role="option" aria-selected={o.value === value}
              className={o.value === value ? "on" : ""} onClick={() => { onChange(o.value); setOpen(false); setQ(""); }}>{o.label}</button>))}
        </div>)}
    </div>);
}
