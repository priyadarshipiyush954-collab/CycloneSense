// Run after npm run build. Set CHROMIUM_BIN to an installed Chrome or Edge executable.
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { mkdtemp, rm, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { promisify } from "node:util";
import { dashboardFixture } from "./dashboardFixture.mjs";

const browser = process.env.CHROMIUM_BIN;
if (!browser) throw Error("Set CHROMIUM_BIN to an installed Chromium browser.");
const profile = await mkdtemp(join(tmpdir(), "cyclone-feed-smoke-"));
const release = JSON.parse(await readFile("dist/release.json", "utf8"));
assert.equal(release.runtimeProfile, "frontend-build");
if (!process.env.RELEASE_SHA && !process.env.VERCEL_GIT_COMMIT_SHA) assert.equal(release.commitSha, null);
const { server, windCases, select } = await dashboardFixture(true);
try {
  for (const scenario of ["unavailable", "unknown", "healthy", "partial", "stale", "confirmed-empty", "unconfirmed-empty", "failed-after-zero", "replay", ...Object.keys(windCases)]) {
    select(scenario);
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
