import React from "react";
import { createRoot } from "react-dom/client";
import { Welcome } from "./Welcome";
import { App } from "./App";
import "@fontsource-variable/bricolage-grotesque/wdth.css";
import "./styles.css";

const container = document.getElementById("root");
if (container) {
  const root = createRoot(container);
  root.render(
    <React.StrictMode>
      {new URLSearchParams(location.search).get("view")==="welcome" ? <Welcome /> : <App />}
    </React.StrictMode>
  );
}
