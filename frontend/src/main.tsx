import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import "antd/dist/reset.css";
import "./styles.css";
import AppProviders from "./app/providers/AppProviders";
import AppRoutes from "./app/router";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppProviders><BrowserRouter><AppRoutes /></BrowserRouter></AppProviders>
  </StrictMode>,
);
