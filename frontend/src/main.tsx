import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@/App";
import copy from "@/copy/vi.json";
import "@/styles.css";

const root = document.getElementById("root");
if (!root) {
  throw new Error("Missing React root element.");
}

document.title = copy.home.title;
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
