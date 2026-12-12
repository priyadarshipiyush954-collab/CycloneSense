# Active cyclone feed contract

`GET /api/active-cyclones` keeps `ok,stale,fetchedAt,cyclones,source` for existing callers. Here `ok` means usable accepted records exist, including an accepted empty page; it does not certify coverage. New consumers must use `state,currentCount,lastKnown,reason`. The former free-text provider error is replaced by a sanitized category. Do not infer current activity from array length.

| Field | Meaning |
|---|---|
| provider / product / scope | GDACS / cyclone-events / worldwide ten-day TC search, first 100 features. Near-India is a filter over those records. |
| complete / canAssertAbsence | Snapshot coverage and absence capability. Both false in the implemented provider adapter. |
| lastAttempt / lastSuccess | Start of last upstream attempt and receipt of last validated response. A cache read advances neither. UTC ISO strings or null. |
| sourceTime | Product-wide source issue/observation time. Null because this search does not provide a verified common issue time. Per-event from/updated fields are independently parsed. |
| freshnessDeadline / policy | Retrieval-based deadline and policy identifier gdacs-retrieval-v1. No scientific validity claim. |
| currentCount | Confirmed count or null. Zero needs fresh complete evidence and absence capability. |
| lastKnown | Null or accepted snapshot metadata: receivedAt, freshnessDeadline, sourceTime, completeness, absence capability and reportedCount. A reported count may be zero for an accepted empty search. |
| reason | Null, partial_coverage, freshness_expired, provider_timeout, provider_http, invalid_json, invalid_schema or network_error. No raw provider message. |

**Precedence:** no snapshot → unknown until evaluated, unavailable after failure. With a snapshot, now at or after the deadline → stale, including during failure cooldown. Before the deadline, failed refresh or partial coverage → degraded. Otherwise healthy. A complete empty snapshot lacking absence capability reports no events, with currentCount null. A fresh successful retry clears failure; the actual adapter returns to degraded/partial because a successful first page cannot prove coverage.

**Engineering defaults:** cache reuse 10 minutes, maximum retrieval age 30 minutes (three poll intervals), configurable via GDACS_FEED_MAX_AGE_MS as a positive integer up to one day. Invalid configuration uses the default. Cache reuse never extends beyond the freshness deadline. One upstream attempt with a 12-second deadline includes JSON body consumption; failed attempts are suppressed for one minute per process. Browser poll uses an 18-second deadline. There are no immediate retry loops. A failed dashboard request preserves available client records and separately records the attempted refresh.

**Example:** if the 06:00Z partial page contains two events and the 06:10Z refresh fails, currentCount stays null and the two records become last-known. At 06:30Z they are stale even if cached. A later accepted empty page has reportedCount 0 and currentCount null. These times are synthetic.
