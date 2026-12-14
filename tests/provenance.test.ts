import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { provenance, providerWind, utcStamp } from "../shared/provenance";
import { parseActiveCyclones } from "../server/gdacs";
import { labelToIso } from "../server/gdacsTrack";

test("GDACS serialization preserves units and distinguishes retrieval from observation", () => {
  const [event] = parseActiveCyclones({ features: [{ properties: { eventtype: "TC", iscurrent: true,
    severitydata: { severity: 18.52, severityunit: "km/h" } }, geometry: { type: "Point", coordinates: [80, 12] } }] }, 0);
  const wire = JSON.parse(JSON.stringify(event));
  assert.equal(wire.provenance.sourceClass, "provider_reported");
  assert.equal(wire.provenance.observedAt, null);
  assert.equal(wire.provenance.retrievedAt, "1970-01-01T00:00:00.000Z");
  assert.equal(wire.windSource.originalValue, 18.52);
  assert.equal(wire.windKt, 10);
  assert.equal(wire.alert, "Unknown");
});

test("wind conversions preserve unknown averaging and reject invalid quantities", () => {
  assert.equal(providerWind(1852, "m/s").kt, 3600);
  assert.equal(providerWind(5, "kt").averagingPeriod, null);
  for (const value of [Infinity, NaN, -2, null, ""]) assert.equal(providerWind(value, "kt").kt, null);
  assert.equal(providerWind(100, undefined).kt, null);
  assert.equal(providerWind(100, "unknown").kt, null);
});

test("missing year and impossible dates stay unknown", () => {
  assert.equal(labelToIso("12/01 10:30 UTC", null), null);
  assert.equal(utcStamp("2025-02-29T01:00Z"), null);
  assert.equal(utcStamp("2024-02-29T01:00+01:00"), "2024-02-29T00:00:00.000Z");
});

test("synthetic advisory fixture needs issuer, product and evidence", () => {
  assert.throws(() => provenance("official_advisory", null, "fixture", null, []));
  const fixture = provenance("official_advisory", "Fixture", "Fixture", "fixture", ["Synthetic"],
    { issuer: "Test authority", sourceRef: "urn:fixture" });
  assert.equal(fixture.operationalEligibility, "not_approved");
  assert.equal(provenance("unknown", null, null, null, []).provider, null);
});

test("replay export is retrospective and archived MAE is absent from the dashboard", () => {
  const data = JSON.parse(readFileSync("public/demo-storms.json", "utf8"));
  assert.equal(data.scientificSource.sourceClass, "historical_best_track");
  assert.equal(data.scientificSource.revision, null);
  assert.doesNotMatch(readFileSync("src/App.tsx", "utf8"), /16\\.42/);
});
