// Run after npm run build. Set CHROMIUM_BIN to an installed Chrome or Edge executable.
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { promisify } from "node:util";
import express from "express";

const browser = process.env.CHROMIUM_BIN;
if (!browser) throw Error("Set CHROMIUM_BIN to an installed Chromium browser.");
const profile = await mkdtemp(join(tmpdir(), "cyclone-feed-smoke-"));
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
  const available = scenario !== "unavailable" && scenario !== "unknown";
  const failedRefresh = scenario === "failed-after-zero";
  const empty = scenario === "confirmed-empty" || scenario === "unconfirmed-empty" || failedRefresh;
  const selected = empty ? [] : events;
  res.json({ provider: "GDACS", product: "cyclone-events", policy: "gdacs-retrieval-v1",
    lastAttempt: scenario === "unknown" ? null : new Date(now).toISOString(),
    reason: scenario === "unavailable" || failedRefresh ? "provider_timeout" : null,
    cyclones: available ? selected : [], lastKnown: available ? { receivedAt: received,
      freshnessDeadline: new Date(Date.parse(received) + 1800000).toISOString(),
      complete: scenario === "healthy" || empty, canAssertAbsence: scenario === "confirmed-empty" || failedRefresh,
      sourceTime: null, reportedCount: selected.length } : null });
});
app.use("/api", (_req, res) => res.status(503).json({ detail: "offline fixture" }));
app.use(express.static("dist"));
const server = app.listen(0, "127.0.0.1");
await new Promise((ok, fail) => { server.once("listening", ok); server.once("error", fail); });
try {
  for (scenario of ["unavailable", "unknown", "healthy", "partial", "stale", "confirmed-empty", "unconfirmed-empty", "failed-after-zero"]) {
    const { stdout } = await promisify(execFile)(browser, ["--headless", "--disable-gpu", "--no-first-run",
      "--disable-background-networking", "--disable-extensions", "--user-data-dir=" + profile,
      "--virtual-time-budget=2500", "--dump-dom", "http://127.0.0.1:" + server.address().port],
      { timeout: 35000, maxBuffer: 4 * 1024 * 1024, windowsHide: true });
    assert.match(stdout, /Situation summary/);
    if (scenario === "unavailable" || scenario === "unknown") {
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
