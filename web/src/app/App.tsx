import { Navigate, Route, Routes } from "react-router-dom";
import { Shell } from "../components/Shell";
import { Overview } from "../features/overview/Overview";
import { Rankings } from "../features/rankings/Rankings";
import { Player } from "../features/player/Player";
import { Quality } from "../features/quality/Quality";
import { MatplotlibDashboard } from "../features/matplotlib/MatplotlibDashboard";

export const App = () => (
  <Shell>
    <Routes>
      <Route path="/" element={<Navigate to="/overview" replace />} />
      <Route path="/overview" element={<Overview />} />
      <Route path="/rankings" element={<Rankings />} />
      <Route path="/player" element={<Player />} />
      <Route path="/quality" element={<Quality />} />
      <Route path="/matplotlib" element={<MatplotlibDashboard />} />
      <Route path="*" element={<Navigate to="/overview" replace />} />
    </Routes>
  </Shell>);
