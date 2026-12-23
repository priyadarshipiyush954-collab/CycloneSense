import React from "react";
import { createRoot } from "react-dom/client";
import { Welcome } from "./Welcome";
import { App } from "./App";
import { title } from "./Workspace";
import "@fontsource-variable/bricolage-grotesque/wdth.css";
import "./styles.css";

const container = document.getElementById("root");
if (container) {
  const welcome = new URLSearchParams(location.search).get("view")==="welcome";
  document.title = welcome ? "CycloneSense · Coastal cyclone screening" : title + " · CycloneSense";
  const root = createRoot(container);
  root.render(
    <React.StrictMode>
      {welcome ? <Welcome /> : <App />}
    </React.StrictMode>
  );
}
