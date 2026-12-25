import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ThemeProvider } from "./core/theme";
import { FiltersProvider } from "./core/filters";
import { App } from "./app/App";
import "./styles/tokens.css";
import "./styles/app.css";
createRoot(document.getElementById("root")!).render(
  <StrictMode><ThemeProvider><FiltersProvider><BrowserRouter><App /></BrowserRouter></FiltersProvider></ThemeProvider></StrictMode>);
