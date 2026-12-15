import { test } from "node:test";
import assert from "node:assert/strict";
import { once } from "node:events";
import express from "express";
import { readFeed } from "../shared/cycloneFeed.ts";

test("monitoring and function contracts under provider and research failures", async t => {
  const request = globalThis.fetch;
  const now = Date.now();
  let elapsed = 0;
  t.mock.method(Date, "now", () => now + elapsed);
  let provider = "timeout";
  // Capture the stub before the GDACS singleton is constructed. Never contact an upstream.
  t.mock.method(globalThis, "fetch", async url => {
    if (new URL(url).hostname === "127.0.0.1") throw new Error("private upstream");
    if (provider === "timeout") throw new DOMException("timeout", "TimeoutError");
    if (provider === "malformed") return Response.json({features:null});
    return Response.json({type:"FeatureCollection", features:[{
      type:"Feature", geometry:{type:"Point",coordinates:[88,17]},
      properties:{eventtype:"TC",eventid:42,eventname:"Fixture",iscurrent:"true",
        severitydata:{severity:50,severityunit:"unknown"}}
    }]});
  });
  process.env.PYTHON_API_URL = "http://127.0.0.1:1";
  delete process.env.RELEASE_SHA;
  delete process.env.VERCEL_GIT_COMMIT_SHA;
  const { registerMonitoring } = await import("../server/monitoring.ts");
  const app = express();
  registerMonitoring(app);
  const functions = express();
  for (const route of ["active-cyclones", "cyclone-track", "capabilities", "predict/wind"]) {
    const { default: handler } = await import("../api/" + route + ".ts");
    functions.all("/api/" + route, handler);
  }
  async function start(router) {
    const server = router.listen(0, "127.0.0.1");
    t.after(() => server.close());
    await once(server, "listening");
    return async (path, status = 200, method = "GET") => {
      const res = await request("http://127.0.0.1:" + server.address().port + "/api/" + path, {method});
      assert.equal(res.status, status, path);
      return res.json();
    };
  }
  const node = await start(app);
  const edge = await start(functions);
  assert.equal((await node("health")).release.commitSha, null);
  assert.deepEqual(await node("cyclone-track?eventId=bad",400), await edge("cyclone-track?eventId=bad",400));
  for (const [mode, reason] of [["timeout","provider_timeout"], ["malformed","invalid_schema"], ["ok","partial_coverage"]]) {
    elapsed += 61000;
    provider = mode;
    const raw = await node("active-cyclones");
    assert.deepEqual(raw, await edge("active-cyclones"));
    const feed = readFeed(raw, Date.now());
    assert.equal(feed.reason, reason);
    assert.equal(feed.currentCount, null);
    if (mode === "ok") {
      assert.equal(feed.cyclones[0].windKt, null);
      assert.equal(feed.cyclones[0].updated, null);
      assert.equal(feed.provenance.sourceClass, "provider_reported");
      assert.equal(feed.lastSuccess, new Date(Date.now()).toISOString());
    } else assert.equal(feed.state, "unavailable");
  }
  assert.deepEqual(await node("capabilities",503), {code:"CAPABILITIES_UNAVAILABLE", detail:"Research capabilities unknown."});
  const caps = await edge("capabilities");
  assert.equal(caps.release.commitSha, null);
  assert.equal(caps.capabilities.find(c => c.id === "image_wind_regression").available, false);
  assert.equal((await node("predict/wind",415,"POST")).code, "INVALID_INPUT");
  const wind = await edge("predict/wind",503,"POST");
  assert.equal(wind.code, "RUNTIME_UNSUPPORTED");
  assert.equal(wind.provenance.sourceClass, "unavailable");
});
