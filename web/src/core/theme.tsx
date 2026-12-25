import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
export const FX_MAX = 80, FX_DEFAULT = 65;   // the cap is enforced here, not only in the slider
type Theme = "dark" | "light";
interface Ctx { theme: Theme; toggle(): void; fx: number; setFx(v: number): void; resetFx(): void }
const C = createContext<Ctx>(null!);
export const useTheme = () => useContext(C);
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>("dark");
  const [fx, set] = useState(FX_DEFAULT);
  const setFx = (v: number) => set(Math.min(FX_MAX, Math.max(0, v)));
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.setProperty("--fx", String(fx / 100));
  }, [theme, fx]);
  return <C.Provider value={{ theme, toggle: () => setTheme(t => (t === "dark" ? "light" : "dark")), fx, setFx, resetFx: () => set(FX_DEFAULT) }}>{children}</C.Provider>;
}
