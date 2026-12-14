// Run after npm run build. Set CHROMIUM_BIN to an installed Chrome or Edge executable.
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtemp, rm, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { promisify } from "node:util";
import express from "express";

const browser = process.env.CHROMIUM_BIN;
if (!browser) throw Error("Set CHROMIUM_BIN to an installed Chromium browser.");
const profile = await mkdtemp(join(tmpdir(), "cyclone-feed-smoke-"));
const release = JSON.parse(await readFile("dist/release.json", "utf8"));
assert.equal(release.runtimeProfile, "frontend-build");
if (!process.env.RELEASE_SHA && !process.env.VERCEL_GIT_COMMIT_SHA) assert.equal(release.commitSha, null);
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
  const events = [{ id: "100", episodeId: null, name: "Fixture Storm", nio: true, alert: "Green",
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
  res.type("html").send((scenario === "replay" || scenario in windCases) ? html.replace("</body>", '<script src="/select-replay.js"></script></body>') : html);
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
try {
  for (scenario of ["unavailable", "unknown", "healthy", "partial", "stale", "confirmed-empty", "unconfirmed-empty", "failed-after-zero", "replay", ...Object.keys(windCases)]) {
    const { stdout } = await promisify(execFile)(browser, ["--headless", "--disable-gpu", "--no-first-run",
      "--disable-background-networking", "--disable-extensions", "--user-data-dir=" + profile,
      "--virtual-time-budget=2500", "--dump-dom", "http://127.0.0.1:" + server.address().port],
      { timeout: 35000, maxBuffer: 4 * 1024 * 1024, windowsHide: true });
    assert.match(stdout, /Situation summary/);
    assert.match(stdout, /No official advisory feed is integrated/);
    assert.match(stdout, /Acquisition time unknown/);
    assert.match(stdout, /Historical replay uses NOAA IBTrACS/);
    if (scenario in windCases) {
      assert.ok(stdout.includes(windCases[scenario]), scenario);
      assert.match(stdout, /fixture.png/);
      if (scenario === "fixture") assert.match(stdout, /Synthetic wind example/);
      else assert.match(stdout, /class="wind-submit"[^>]*disabled/);
    }
    if (scenario === "healthy" || scenario === "partial") {
      assert.match(stdout, /Observation time unknown/);
      assert.match(stdout, /Experimental waypoints with uncalibrated error radii/);
      assert.match(stdout, scenario === "healthy" ? /Experimental sequence model/ : /Motion extrapolation/);
    }
    if (scenario === "replay") {
      assert.match(stdout, /GDACS feed unavailable/);
      assert.match(stdout, /Historical best track from NOAA IBTrACS/);
      assert.match(stdout, /Experimental replay against historical best track/);
      assert.match(stdout, /Motion extrapolation/);
      assert.match(stdout, /Trained trajectory unavailable/);
      assert.doesNotMatch(stdout, /\b0 active\b/);
    } else if (scenario === "unavailable" || scenario === "unknown") {
      assert.match(stdout, scenario === "unavailable" ? /GDACS feed unavailable/ : /GDACS status not established/);
      assert.match(stdout, /Current count unknown/);
      assert.doesNotMatch(stdout, /\b0 active\b|No active storms to compare|Worldwide: 0/);
    } else if (scenario === "failed-after-zero") {
      assert.match(stdout, /Refresh failed\. Last-known reports/);
      assert.match(stdout, /Current count unknown/);
      assert.match(stdout, /Worldwide: 0\. Last-known events/);
      assert.doesNotMatch(stdout, /\b0 active\b/);
    } else if (scenario === "confirmed-empty") {
      assert.match(stdout, /0 active storms in Worldwide GDACS/);
    } else if (scenario === "unconfirmed-empty") {
      assert.match(stdout, /absence is unconfirmed/);
      assert.doesNotMatch(stdout, />0 active</);
    } else {
      const label = scenario === "stale" ? "Last-known" : "Reported";
      assert.ok(stdout.includes('<b>' + label + ': Fixture Storm</b>'), "list/detail label");
      assert.ok(stdout.includes('<span>' + label + ': Fixture Storm</span>'), "Leaflet tooltip label");
      if (scenario === "healthy") assert.match(stdout, />1 active</);
      if (scenario === "partial") assert.match(stdout, /Partial GDACS coverage/);
      if (scenario === "stale") assert.match(stdout, /Stale GDACS feed/);
    }
    console.log(scenario + " rendered: PASS");
  }
} finally {
  server.close();
  if (dirname(profile) === resolve(tmpdir())) await rm(profile, { recursive: true, force: true, maxRetries: 4, retryDelay: 200 });
}
