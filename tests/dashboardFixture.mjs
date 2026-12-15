import express from "express";
import { readFile } from "node:fs/promises";

export async function dashboardFixture(automate = false) {
  const app = express();
  let scenario = "unavailable";
  app.use((_req, res, next) => {
    res.set("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self'");
    next();
  });
  app.get("/api/active-cyclones", (_req, res) => {
    const now = Date.now();
    const stale = scenario === "stale";
    const received = new Date(now - (stale ? 3600000 : 5000)).toISOString();
    const events = [{ id: "100", episodeId: null, name: scenario === "long-name" ? "Cyclone".repeat(12) : "Fixture Storm", nio: true, alert: "Green",
      windKt: 45, lat: 17, lon: 88, from: null, updated: null, url: null }];
    const available = scenario !== "unavailable" && scenario !== "unknown" && scenario !== "replay";
    const failedRefresh = scenario === "failed-after-zero";
    const empty = scenario === "confirmed-empty" || scenario === "unconfirmed-empty" || failedRefresh;
    const selected = empty ? [] : events;
    res.json({ provider: "GDACS", product: "cyclone-events", policy: "gdacs-retrieval-v1",
      lastAttempt: scenario === "unknown" ? null : new Date(now).toISOString(),
      reason: scenario === "unavailable" || scenario === "replay" || failedRefresh ? "provider_timeout" : null,
      cyclones: available ? selected : [], lastKnown: available ? { receivedAt: received,
        freshnessDeadline: new Date(Date.parse(received) + 1800000).toISOString(),
        complete: scenario === "healthy" || empty, canAssertAbsence: scenario === "confirmed-empty" || failedRefresh,
        sourceTime: null, reportedCount: selected.length } : null });
  });
  app.post("/api/predict/trajectory", (_req, res) => {
    const trained = scenario === "healthy";
    res.json({
      source: trained ? "trained-sequence-model" : "physics-extrapolation",
      provenance: { sourceClass: trained ? "experimental_prediction" : "heuristic_estimate" },
      region: "Bay of Bengal", model: "Synthetic fixture", inputs_imputed: [], observations_used: 1,
      forecast_generated_at: "2026-01-01T00:00:00Z", current_metrics: { lat: 17, lon: 88 },
      summary: { peak_wind_kt: 45, min_pressure_hpa: 990, pressure_change_hpa: 0, forecast_track_km: 100 },
      landfall_estimate: { projected: false, note: "Synthetic only" },
      waypoints: [6, 12, 24, 48].map(hour => ({ forecast_hour: hour, lat: 17 + hour / 24,
        lon: 88, wind_kt: 45, pressure_hpa: 990, uncertainty_radius_km: 40 })),
    });
  });
  const windCases = {
    missing: "Model A weights are missing.",
    verification_failed: "Wind artifact verification failed.",
    unsupported_runtime: "Image regression is unsupported on this runtime.",
    offline: "Wind model status unknown.",
    disconnected: "Wind model status unknown.",
    fixture: "Synthetic example ready.",
  };
  if (process.env.CHECK_RESEARCH === "1") windCases.container = windCases.missing;
  app.get("/api/capabilities", async (_req, res) => {
    if (scenario === "container") {
      try {
        const upstream = await fetch("http://127.0.0.1:18254/capabilities", { signal: AbortSignal.timeout(5000) });
        if (!upstream.ok) return res.sendStatus(503);
        return res.json(await upstream.json());
      } catch {
        return res.sendStatus(503);
      }
    }
    if (scenario === "disconnected") return res.destroy();
    if (scenario === "offline") return res.sendStatus(503);
    const state = scenario in windCases ? scenario : "missing";
    res.json({ capabilities: [{ id: "image_wind_regression", state, available: state === "fixture",
      method: state === "fixture" ? "synthetic_example" : "image-regression" }] });
  });
  app.post("/api/predict/wind", (_req, res) => {
    res.json({ provenance: { sourceClass: "synthetic_example" }, unit: "kt", category: "Fixture",
      raw_prediction_kt: 42, application_prediction_kt: 42, normalized_model_output: 0.42 });
  });
  app.use("/api", (_req, res) => res.status(503).json({ detail: "offline fixture" }));
  app.get("/", async (_req, res) => {
    const html = await readFile("dist/index.html", "utf8");
    res.type("html").send(automate && (scenario === "replay" || scenario in windCases) ? html.replace("</body>", '<script src="/select-replay.js"></script></body>') : html);
  });
  app.get("/select-replay.js", (_req, res) => {
    if (scenario !== "replay") {
      res.type("js").send(`
        const timer = setInterval(() => {
          const input = document.querySelector("#wind-image");
          if (!input || !document.body.innerText.includes(${JSON.stringify(windCases[scenario])})) return;
          clearInterval(timer);
          const files = new DataTransfer();
          files.items.add(new File(["fixture"], "fixture.png", { type: "image/png" }));
          input.files = files.files;
          input.dispatchEvent(new Event("change", { bubbles: true }));
          setTimeout(() => document.querySelector(".wind-submit").click(), 100);
        }, 50);
      `);
      return;
    }
    res.type("js").send("const timer = setInterval(() => { const button = document.querySelector('.tj-demo-row button:nth-child(2)'); if (button) { clearInterval(timer); button.click(); } }, 50);");
  });
  app.use(express.static("dist"));
  const server = app.listen(0, "127.0.0.1");
  await new Promise((ok, fail) => { server.once("listening", ok); server.once("error", fail); });
  return { server, windCases, select(value) { scenario = value; } };
}
