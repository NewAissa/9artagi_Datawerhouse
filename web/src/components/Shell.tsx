import { NavLink, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import { NAV } from "../app/nav";
import { FX_MAX, useTheme } from "../core/theme";
import { FilterBar } from "./FilterBar";

export function Shell({ children }: { children: ReactNode }) {
  const { theme, toggle, fx, setFx, resetFx } = useTheme();
  const path = useLocation().pathname;
  const here = NAV.find(n => path.startsWith(n.to)) ?? NAV[0];
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          <img src="/logo_ftf.png" alt="Tunisian Football Federation" />
          <span className="sep" />
          <img src="/logo_9artagi.png" alt="9ARTAGI" />
        </div>
        <nav aria-label="Sections">
          {NAV.map(n => <NavLink key={n.to} to={n.to}><b>{n.label}</b><small>{n.hint}</small></NavLink>)}
        </nav>
        <p className="side-note">Decision support only. Recommendations never replace the coaches' selection. Eligibility is never assumed.</p>
      </aside>
      <div className="main">
        <header className="top">
          <div><h1>{here.label}</h1><p className="muted">{here.hint}</p></div>
          <label className="fx" title="Intensity of glass, glow and gradients. Text and numbers are never affected.">
            Intensity {fx}%
            <input type="range" min={0} max={FX_MAX} value={fx} onChange={e => setFx(+e.target.value)} aria-label="Visual intensity, maximum 80%" />
            <button onClick={resetFx} className="ghost">Reset</button>
          </label>
          <button onClick={toggle} className="ghost" aria-label="Switch theme">{theme === "dark" ? "Light" : "Dark"} mode</button>
        </header>
        <FilterBar />
        <main>{children}</main>
        <footer>© 2027 — 9ARTAGI | Tunisian Football Federation (FTF). All Rights Reserved.</footer>
      </div>
    </div>);
}
