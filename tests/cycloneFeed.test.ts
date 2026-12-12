import assert from "node:assert/strict";
import test from "node:test";
import { createCycloneFeed } from "../server/gdacs";
import { describeFeed, feedResult, readFeed, type Snapshot } from "../shared/cycloneFeed";

const start = Date.UTC(2026, 0, 1);
const iso = (at: number) => new Date(at).toISOString();
const event = { type: "Feature", properties: { eventtype: "TC", eventname: "Fixture", iscurrent: true },
  geometry: { type: "Point", coordinates: [88, 17] } };
const success = (features: unknown[] = [event]) => Response.json({ type: "FeatureCollection", features });
const complete: Snapshot = { receivedAt: iso(start), freshnessDeadline: iso(start + 100), sourceTime: null,
  complete: true, canAssertAbsence: true, reportedCount: 0 };

test("loading and unevaluated states do not assert activity", () => {
  assert.match(describeFeed(null), /Loading/);
  const feed = feedResult(null, [], null, null, start);
  assert.equal(feed.state, "unknown");
  assert.equal(feed.currentCount, null);
  assert.match(describeFeed(feed), /not established/);
});

test("complete and fresh evidence gates counts; absence needs additional capability", () => {
  const known = feedResult(complete, [], iso(start), null, start);
  assert.equal(readFeed(JSON.parse(JSON.stringify(known)), start).currentCount, 0);
  assert.match(describeFeed(known), /0 active storms in Worldwide GDACS/);
  const reported = feedResult({ ...complete, canAssertAbsence: false }, [], iso(start), null, start);
  assert.equal(reported.currentCount, null);
  assert.match(describeFeed(reported), /absence is unconfirmed/);
  const one = feedResult({ ...complete, reportedCount: 1 }, [], iso(start), null, start);
  assert.equal(one.currentCount, 1);
});

function harness() {
  let now = start;
  let calls = 0;
  let reply: () => Response | Promise<Response> = () => success();
  const get = createCycloneFeed({ clock: () => now, ttl: 10, maxAge: 100, cooldown: 5,
    request: async () => { calls++; return reply(); } });
  return { get, calls: () => calls, advance: (ms: number) => { now += ms; },
    respond: (next: typeof reply) => { reply = next; } };
}

for (const [reason, response] of [
  ["provider_http", () => new Response(null, { status: 500 })],
  ["provider_timeout", () => { throw new DOMException("fixture", "TimeoutError"); }],
  ["network_error", () => { throw Error("private upstream details"); }],
  ["invalid_json", () => new Response("{")],
  ["invalid_schema", () => Response.json({ features: [] })],
  ["invalid_schema", () => success([{ ...event, geometry: { type: "Point", coordinates: [0, 999] } }])],
] as const) {
  test("cold failure is unknown activity: " + reason + " / " + response.toString().slice(0, 30), async () => {
    const h = harness(); h.respond(response);
    const result = await h.get();
    assert.equal(result.state, "unavailable"); assert.equal(result.reason, reason);
    assert.equal(result.lastKnown, null); assert.equal(result.lastSuccess, null);
    const wire = JSON.stringify(result);
    assert.equal(JSON.parse(wire).currentCount, null);
    assert.doesNotMatch(wire, /private upstream/);
    assert.match(describeFeed(readFeed(JSON.parse(wire), start)), /unavailable/);
  });
}

test("accepted partial events and an empty page never establish worldwide absence", async () => {
  const h = harness();
  const one = await h.get();
  assert.equal(one.state, "degraded"); assert.equal(one.lastKnown?.reportedCount, 1);
  assert.equal(one.currentCount, null); assert.equal(one.sourceTime, null);
  assert.equal(one.cyclones[0].updated, null);
  h.advance(10); h.respond(() => success([]));
  const empty = await h.get();
  assert.equal(empty.lastKnown?.reportedCount, 0); assert.equal(empty.currentCount, null);
  assert.match(describeFeed(empty), /0 reported events/);
});

test("invalid and valid event timestamps stay separate from retrieval", async () => {
  for (const [raw, expected] of [["nonsense", null], ["2025-12-31T12:00:00", "2025-12-31T12:00:00.000Z"]]) {
    const h = harness(); h.respond(() => success([{ ...event, properties: { ...event.properties, datemodified: raw } }]));
    const feed = await h.get();
    assert.equal(feed.cyclones[0].updated, expected);
    assert.equal(feed.sourceTime, null);
    assert.equal(feed.lastSuccess, iso(start));
  }
});

test("cache hits, failed refresh, cooldown, expiry boundary and recovery", async () => {
  const h = harness();
  const first = await h.get();
  h.advance(9); await h.get(); assert.equal(h.calls(), 1);
  h.respond(() => Response.json({})); h.advance(1);
  const failed = await h.get();
  assert.equal(failed.state, "degraded"); assert.equal(failed.lastAttempt, iso(start + 10));
  assert.deepEqual(failed.lastKnown, first.lastKnown); assert.deepEqual(failed.cyclones, first.cyclones);
  assert.match(describeFeed(failed), /Last-known reports/);
  h.advance(4); await h.get(); assert.equal(h.calls(), 2);
  h.advance(85); assert.equal((await h.get()).state, "degraded");
  h.advance(1); const stale = await h.get();
  assert.equal(stale.state, "stale"); assert.equal(stale.currentCount, null);
  assert.equal(stale.lastSuccess, iso(start));
  assert.equal(readFeed(first, start + 100).state, "stale");
  h.advance(5); h.respond(() => success([]));
  const recovered = await h.get();
  assert.equal(recovered.state, "degraded"); assert.equal(recovered.reason, "partial_coverage");
  assert.equal(recovered.lastSuccess, iso(start + 105)); assert.equal(recovered.stale, false);
});

test("concurrent refresh has one upstream attempt", async () => {
  const h = harness();
  let resolve!: (response: Response) => void;
  h.respond(() => new Promise<Response>(r => { resolve = r; }));
  const a = h.get(), b = h.get(); assert.equal(h.calls(), 1);
  resolve(success()); assert.deepEqual(await a, await b);
});

test("client rejects legacy and inconsistent snapshot shapes", async () => {
  assert.throws(() => readFeed({ ok: true, cyclones: [] }, start));
  const good = await harness().get();
  assert.throws(() => readFeed({ ...good, cyclones: [] }, start));
  assert.throws(() => readFeed({ ...good, lastKnown: { ...good.lastKnown, freshnessDeadline: "invalid" } }, start));
});
