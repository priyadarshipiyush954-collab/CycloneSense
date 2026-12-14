import { provenance, type Provenance, type providerWind } from "./provenance.js";

export type FeedHealthState = "healthy" | "degraded" | "stale" | "unavailable" | "unknown";
export type Failure = "provider_timeout" | "provider_http" | "invalid_json" | "invalid_schema" | "network_error";
export interface ActiveCyclone {
  id: string;
  windSource?: ReturnType<typeof providerWind>;
  provenance?: Provenance;
  episodeId: string | null;
  name: string;
  nio: boolean;
  alert: string;
  windKt: number | null;
  lat: number;
  lon: number;
  from: string | null;
  updated: string | null;
  url: string | null;
}

export interface Snapshot {
  receivedAt: string;
  freshnessDeadline: string;
  sourceTime: string | null;
  complete: boolean;
  canAssertAbsence: boolean;
  reportedCount: number;
}

export interface ActiveCycloneResult {
  provider: "GDACS";
  product: "cyclone-events";
  scope: string;
  provenance: Provenance;
  policy: string;
  state: FeedHealthState;
  complete: boolean;
  canAssertAbsence: boolean;
  currentCount: number | null;
  lastAttempt: string | null;
  lastSuccess: string | null;
  sourceTime: string | null;
  freshnessDeadline: string | null;
  lastKnown: Snapshot | null;
  reason: Failure | "partial_coverage" | "freshness_expired" | null;
  // Compatibility fields. cyclones are the last accepted reported events.
  ok: boolean;
  stale: boolean;
  fetchedAt: string | null;
  cyclones: ActiveCyclone[];
  source: string;
}

export function feedResult(snapshot: Snapshot | null, cyclones: ActiveCyclone[], lastAttempt: string | null,
  failure: Failure | null, now: number): ActiveCycloneResult {
  let state: FeedHealthState;
  if (!snapshot) state = failure ? "unavailable" : "unknown";
  else if (now >= Date.parse(snapshot.freshnessDeadline)) state = "stale";
  else if (failure || !snapshot.complete) state = "degraded";
  else state = "healthy";
  const count = snapshot?.reportedCount ?? null;
  const currentCount = state === "healthy" && (count !== 0 || snapshot?.canAssertAbsence) ? count : null;
  return {
    provider: "GDACS", product: "cyclone-events", scope: "Worldwide GDACS 10-day TC search (first 100 features)",
    provenance: provenance(snapshot ? "provider_reported" : state === "unknown" ? "unknown" : "unavailable", "GDACS", "cyclone-events", "Capped TC event search", ["Secondary event awareness; regional absence unverified."], { observedAt: null, retrievedAt: snapshot?.receivedAt ?? null }),
    policy: "gdacs-retrieval-v1", state, currentCount, lastAttempt, lastSuccess: snapshot?.receivedAt ?? null,
    freshnessDeadline: snapshot?.freshnessDeadline ?? null, sourceTime: snapshot?.sourceTime ?? null,
    lastKnown: snapshot, complete: snapshot?.complete ?? false, canAssertAbsence: snapshot?.canAssertAbsence ?? false,
    reason: failure ?? (state === "stale" ? "freshness_expired" : state === "degraded" ? "partial_coverage" : null),
    ok: snapshot !== null, stale: state === "stale" || (!!failure && !!snapshot),
    fetchedAt: snapshot?.receivedAt ?? null, cyclones, source: "GDACS (gdacs.org)",
  };
}

const failures: Failure[] = ["provider_timeout", "provider_http", "invalid_json", "invalid_schema", "network_error"];
export function failureOf(feed: ActiveCycloneResult): Failure | null {
  return failures.find(reason => reason === feed.reason) ?? null;
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
function utc(value: unknown): value is string {
  return typeof value === "string" && Number.isFinite(Date.parse(value)) && new Date(value).toISOString() === value;
}
const nullableText = (v: unknown) => v === null || typeof v === "string";
function isEvent(v: unknown): v is ActiveCyclone {
  return isObject(v) && typeof v.id === "string" && typeof v.name === "string" && typeof v.nio === "boolean"
    && typeof v.alert === "string" && typeof v.lat === "number" && Math.abs(v.lat) <= 90
    && typeof v.lon === "number" && Math.abs(v.lon) <= 180 && (v.windKt === null || Number.isFinite(v.windKt))
    && [v.episodeId, v.from, v.updated, v.url].every(nullableText);
}

// Rebuild derived fields instead of trusting a count or state from an incompatible response.
export function readFeed(v: unknown, now: number): ActiveCycloneResult {
  if (!isObject(v) || v.provider !== "GDACS" || v.product !== "cyclone-events" || v.policy !== "gdacs-retrieval-v1"
    || !Array.isArray(v.cyclones) || !v.cyclones.every(isEvent) || !(v.lastAttempt === null || utc(v.lastAttempt)))
    throw new Error("Invalid feed contract");
  const s = v.lastKnown;
  if (s !== null && !(isObject(s) && utc(s.receivedAt) && utc(s.freshnessDeadline)
    && Date.parse(s.freshnessDeadline) > Date.parse(s.receivedAt) && (s.sourceTime === null || utc(s.sourceTime))
    && typeof s.complete === "boolean" && typeof s.canAssertAbsence === "boolean" && s.reportedCount === v.cyclones.length))
    throw new Error("Invalid snapshot");
  if (s === null && v.cyclones.length) throw new Error("Missing snapshot");
  const failure = failures.find(reason => reason === v.reason) ?? null;
  if (!failure && ![null, "partial_coverage", "freshness_expired"].includes(v.reason as string | null))
    throw new Error("Invalid feed reason");
  return feedResult(s as Snapshot | null, v.cyclones, v.lastAttempt, failure, now);
}

export function describeFeed(feed: ActiveCycloneResult | null): string {
  if (!feed) return "Loading GDACS cyclone reports…";
  const source = feed.scope;
  switch (feed.state) {
    case "unknown": return "GDACS status not established. Current activity unknown.";
    case "unavailable": return "GDACS feed unavailable. Current activity unknown.";
    case "stale": return "Stale GDACS feed. Last-known reports from " + feed.lastSuccess + ". Current activity unknown.";
    case "degraded": return (feed.reason === "partial_coverage" ? "Partial GDACS coverage. " : "Refresh failed. Last-known reports from " + feed.lastSuccess + ". ")
      + (feed.lastKnown?.reportedCount ?? "Unknown number of") + " reported events in " + source + ". Current activity unknown.";
    case "healthy": return feed.currentCount === null ? "No reported events in " + source + "; absence is unconfirmed."
      : feed.currentCount + " active storms in " + source + ".";
  }
}
