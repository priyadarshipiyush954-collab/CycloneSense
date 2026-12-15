import { featuresOf, record } from "../shared/record.js";
// Turns a GDACS event-list GeoJSON into the active tropical cyclones worldwide, flagging those near India.
// GDACS (UN/EC Global Disaster Alert and Coordination System) is a real, keyless feed.
// Parsing is defensive on purpose: unknown fields are ignored, never invented.

// Per-event track geometry lives alongside, and is re-exported so callers have one import.
export {
  getCycloneTrack,
  parseCycloneTrack,
  type CycloneTrack,
  type CycloneTrackResult,
  type TrackPoint,
} from "./gdacsTrack.js";

import { provenance, providerWind, utcStamp } from "../shared/provenance.js";
import { feedResult, type ActiveCyclone, type ActiveCycloneResult, type Snapshot, type Failure } from "../shared/cycloneFeed.js";
export type { ActiveCyclone, ActiveCycloneResult } from "../shared/cycloneFeed.js";

// North Indian Ocean: Arabian Sea + Bay of Bengal (+ margin)
const NIO = { minLat: 0, maxLat: 32, minLon: 40, maxLon: 100 };

function isCurrent(p: Record<string, unknown>, now: number): boolean {
  if (p.iscurrent !== undefined) return String(p.iscurrent) === "true";
  const ended = Date.parse(utcStamp(p.todate) ?? "");
  return Number.isFinite(ended) && now - ended < 3 * 86_400_000;
}

export function parseActiveCyclones(geojson: unknown, now = Date.now()): ActiveCyclone[] {
  const features = featuresOf(geojson);
  const byEvent = new Map<string, ActiveCyclone>();

  for (const f of features) {
    const p = f?.properties ?? {};
    if (p.eventtype !== "TC" || !isCurrent(p, now)) continue;
    if (f?.geometry?.type !== "Point") continue;
    // A TC event also carries track/cone/first/last points; only the centroid is the current position.
    if (p.Class && p.Class !== "Point_Centroid") continue;

    if (!validPosition(f.geometry.coordinates)) continue;
    const [lon, lat] = f.geometry.coordinates;

    const windSource = providerWind(record(p.severitydata).severity, record(p.severitydata).severityunit);
    const id = String(p.eventid ?? `${p.eventname}-${lat}-${lon}`);
    byEvent.set(id, {
      id,
      episodeId: p.episodeid === undefined || p.episodeid === null ? null : String(p.episodeid),
      name: String(p.eventname || p.name || "Unnamed system"),
      nio: lat >= NIO.minLat && lat <= NIO.maxLat && lon >= NIO.minLon && lon <= NIO.maxLon,
      alert: String(p.alertlevel || "Unknown"),
      windKt: windSource.kt === null ? null : Math.round(windSource.kt),
      windSource,
      provenance: provenance("provider_reported", "GDACS", "cyclone-events", "Reported centroid and severity",
        ["Wind averaging period unknown; alert colour is a humanitarian alert."], { recordId: p.eventid == null ? null : String(p.eventid),
          sourceRef: safeUrl(record(p.url).report ?? record(p.url).details), observedAt: null, retrievedAt: new Date(now).toISOString() }),
      lat,
      lon,
      from: utcStamp(p.fromdate),
      updated: utcStamp(p.datemodified),
      url: safeUrl(record(p.url).report ?? record(p.url).details),
    });
  }
  // North Indian Ocean storms first, then strongest first
  return [...byEvent.values()].sort((a, b) => Number(b.nio) - Number(a.nio) || (b.windKt ?? 0) - (a.windKt ?? 0));
}

// Documented search endpoint (no key). There is no "active only" filter, so ask for the last 10 days and keep current ones.
const gdacsUrl = (now: number) =>
  "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=TC&alertlevel=green;orange;red&pagesize=100&fromdate=" +
  new Date(now - 10 * 86_400_000).toISOString().slice(0, 10);

function safeUrl(value: unknown): string | null {
  return typeof value === "string" && /^https?:\/\//i.test(value) ? value : null;
}
function validPosition(coords: unknown): coords is [number, number] {
  return Array.isArray(coords) && typeof coords[0] === "number" && Math.abs(coords[0]) <= 180
    && typeof coords[1] === "number" && Math.abs(coords[1]) <= 90;
}
function validCollection(value: unknown): boolean {
  const body = record(value);
  return body.type === "FeatureCollection" && Array.isArray(body.features) && featuresOf(body).every((f) => {
    if (f?.type !== "Feature" || typeof f.properties?.eventtype !== "string"
      || typeof f.geometry.type !== "string" || !["Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon"].includes(f.geometry?.type)
      || !Array.isArray(f.geometry.coordinates)) return false;
    const p = f.properties;
    if (p.eventtype !== "TC" || f.geometry.type !== "Point" || (p.Class && p.Class !== "Point_Centroid")) return true;
    return validPosition(f.geometry.coordinates) && (p.iscurrent === undefined ? utcStamp(p.todate) !== null
      : ["true", "false"].includes(String(p.iscurrent)));
  });
}

const MINUTE = 60_000;
const configuredAge = Number(process.env.GDACS_FEED_MAX_AGE_MS);
const defaultAge = Number.isSafeInteger(configuredAge) && configuredAge > 0 && configuredAge <= 86_400_000
  ? configuredAge : 30 * MINUTE;

export function createCycloneFeed({ request = fetch, clock = Date.now, ttl = 10 * MINUTE,
  maxAge = defaultAge, cooldown = MINUTE, timeout = 12_000 } = {}) {
  let snapshot: Snapshot | null = null;
  let events: ActiveCyclone[] = [];
  let attempted: number | null = null;
  let failure: Failure | null = null;
  let pending: Promise<void> | null = null;

  async function refresh() {
    attempted = clock();
    const signal = AbortSignal.timeout(timeout);
    try {
      const response = await request(gdacsUrl(attempted), { signal, headers: { accept: "application/json" } });
      if (!response.ok) { failure = "provider_http"; return; }
      let body: unknown;
      try { body = await response.json(); }
      catch { failure = signal.aborted ? "provider_timeout" : "invalid_json"; return; }
      if (!validCollection(body)) { failure = "invalid_schema"; return; }
      const now = clock();
      const accepted = parseActiveCyclones(body, now);
      // The capped search lacks a verified completeness guarantee and a product-wide issue time.
      const next: Snapshot = { receivedAt: new Date(now).toISOString(),
        freshnessDeadline: new Date(now + maxAge).toISOString(), sourceTime: null,
        complete: false, canAssertAbsence: false, reportedCount: accepted.length };
      snapshot = next;
      events = accepted;
      failure = null;
    } catch (error) {
      failure = signal.aborted || (error instanceof Error && error.name === "TimeoutError") ? "provider_timeout" : "network_error";
    }
  }
  return async function get(): Promise<ActiveCycloneResult> {
    const now = clock();
    const reusable = snapshot && !failure && now - Date.parse(snapshot.receivedAt) < ttl && now < Date.parse(snapshot.freshnessDeadline);
    const backingOff = failure && attempted !== null && now - attempted < cooldown;
    if (!pending && !reusable && !backingOff) pending = refresh().finally(() => { pending = null; });
    if (pending) await pending;
    return feedResult(snapshot, events, attempted === null ? null : new Date(attempted).toISOString(), failure, clock());
  };
}

export const getActiveCyclones = createCycloneFeed();
