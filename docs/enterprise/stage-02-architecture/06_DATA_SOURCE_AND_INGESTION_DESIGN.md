# Data source and ingestion design

GDACS currently has a process-local cache and an explicit failure body (`server/gdacs.ts`). The client defaults missing records to empty (`src/App.tsx:77–79`). Persist product health separately from event counts. A fresh transport response alone does not establish complete regional coverage.

| Product candidate | Purpose and access | Cadence, attribution and approval gate |
|---|---|---|
| [IMD/RSMC](https://rsmcnewdelhi.imd.gov.in/images/pdf/faq.pdf) national cyclone bulletin | Candidate authoritative Indian advisory; initially accept a reviewed original through an authorized channel. | Use issue, expiry and next-update fields. Confirm automated delivery, attribution and redistribution rights. No undocumented API assumed. |
| [INCOIS](https://incois.gov.in/site/services/hwa.jsp) | Evaluate a named coastal wave advisory. | Product-specific validity/coverage; confirm units and rights. Swell is distinct from coastal inundation. |
| [NOAA IBTrACS](https://www.ncei.noaa.gov/products/international-best-track-archive) | Pin historical CSV/NetCDF release for retrospective replay and evaluation. | NOAA documents routine updates; pin retrieval date, subset, agency and citation. Revisions do not represent as-issued intelligence. |
| [NASA Earthdata](https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html) and [GIBS](https://data.nasa.gov/dataset/gibs-web-map-tile-service-wmts) | Discover research granules; request WMTS imagery for display as in `src/gibs.ts`. | Record acquisition interval, collection/version, attribution and caching terms per product. Tile availability is not quantitative site evidence. |
| [GDACS](https://www.gdacs.org/) | Secondary event awareness via existing event/episode parser. | Check source timestamps and scope on each fetch; confirm reuse terms and service expectations. Humanitarian levels remain issuer-specific. |
| [Copernicus Marine](https://data.marine.copernicus.eu/products) | Evaluate an explicitly selected ocean product. | Check grid, issue cycle, datum, coastal skill, attribution and commercial derivative rights before onboarding. |

**Adapter contract.** Fetch with a deadline/cursor → receipt, permitted content reference, checksum, rights version and coverage; validate pagination, source identity, schema, units and times; normalize only after validation. Keep last attempt, last accepted success, issuer time and expiry separate. Retry transient errors with capped exponential backoff, jitter and Retry-After. Quarantine malformed or conflicting payloads. Isolate provider budgets and credentials. Deduplicate by issuer/product/external ID/revision plus content hash; retain corrections and cancellations. Publish atomically and retain last good evidence.

**States.** Healthy = valid, fresh and complete for declared scope. Degraded = partial coverage or failed attempt with still-fresh previous evidence. Stale = last accepted data is past its product deadline. Unavailable = failed attempt without usable snapshot. Unknown = unevaluated source or unapproved freshness policy. Only a healthy product capable of asserting regional absence can return confirmed zero. A bulletin archive alone cannot do that. Illustrative synthetic health payloads:

```json
[
  {"state":"healthy","scope":"NI","current_count":0,"complete":true,"snapshot":"example-a","last_success":"2026-06-01T06:00:00Z","last_attempt":"2026-06-01T06:00:00Z"},
  {"state":"stale","scope":"NI","current_count":null,"last_known":{"count":1,"snapshot":"example-b"},"last_success":"2026-06-01T06:00:00Z","last_attempt":"2026-06-01T08:00:00Z"},
  {"state":"unavailable","scope":"NI","current_count":null,"last_success":null,"last_attempt":"2026-06-01T08:00:00Z","reason":"timeout"}
]
```

Product thresholds and commercial rights remain open. Record steward, terms, permitted retention/display/export and scientific approval before enabling each use. Test cold outage, partial success, timestamp drift, repeated failure, stale cache and recovery; official unavailability must survive even when an experimental prediction succeeds.
