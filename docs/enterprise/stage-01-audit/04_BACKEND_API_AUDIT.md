# Backend and API audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

No route below has application authentication, tenant scoping or versioned enterprise semantics. The active frontend calls the two GDACS endpoints and the trajectory/wind endpoints. Python also exposes a legacy forecast, pattern analysis and demo exports. The default Express Python base is localhost:8000, configurable through `PYTHON_API_URL`. A frontend build can point predictions at a separate service using `VITE_API_URL`.

| Method and endpoint | Implementation and request | Response, validation and errors |
|---|---|---|
| GET /health, /api/health (Node) | `server.ts:12–15`; no input. | Service status only. No provider or artifact readiness check. |
| GET /api/active-cyclones | `server.ts`, `api/active-cyclones.ts`, `server/gdacs.ts`; no input. | GDACS storm list, source, fetch time, ok/stale/error. Timeout and cached fallback. Clients must inspect the body even with HTTP 200. |
| GET /api/cyclone-track | `server.ts:25–35`, `api/cyclone-track.ts`, `server/gdacsTrack.ts`; eventId and optional episodeId. | Numeric ID of 1–12 digits required (400 otherwise). Malformed episode omitted. GDACS geometry, observed fixes, cone, time provenance and stale/error fields. |
| POST /api/predict/trajectory | `server/trajectoryProxy.ts` or `api/predict/trajectory.py`; JSON cyclone_id and observations. | Express requires JSON and caps body at 256 KiB; proxies upstream status and returns 503 on upstream failure. Vercel runs the shared engine, bounds coordinates/intensity and caps at 400 observations. Returns waypoints, source/runtime, imputation and landfall metadata. |
| POST /api/predict/wind | `server/windProxy.ts` or `api/predict/wind.ts`; multipart image and optional pressure. | Express checks multipart (415), streams to FastAPI and propagates response or returns 503. Vercel handler always returns a descriptive 503. |
| GET /health (Python) | `app/main.py:65–67`; no input. | Uptime, model flags, hardware and source telemetry. Some values come from constants, including device default in `app/model.py:87–100`. |
| POST /predict/pattern | `app/main.py:42–76`; uploaded image. | Image-statistics prediction, scores, temperature/pressure proxies and grid. Empty/invalid 400, large 413, wrong type 415. Size check follows full read. |
| POST /predict/wind | `app/main.py:79–139`; image and optional pressure in 800–1050 hPa. | Process-cached model; raw and display wind, category and optional pressure comparison. Bounded read, decode and finite checks. Missing model or invalid numeric result gives 503. |
| POST /predict/trajectory | `app/main.py:141–158`, `app/schemas.py:65–96`; bounded storm ID, ordered fixes, optional wind/pressure/timestamp. | Validates lat/lon and physical value ranges. Returns 422 for unsupported input, 503 on internal forecast failure. Observation list has no matching 400-item ceiling. |
| POST /predict/forecast | `app/main.py:160–163`, `app/model.py:193–203`; legacy ID and observations with wind/pressure. | Legacy response via shared trajectory engine, including extrapolated +72h output. Unexpected errors can expose exception text as HTTP 500. |
| GET /cyclones/active | `app/main.py:165–166`; no input. | Fixed empty list with registry-disconnected message. Separate from dashboard feed. |
| GET /export/geojson | `app/main.py:168–171`; optional cyclone_id. | FeatureCollection derived from fixed example fixes with caller-supplied ID. No event lookup. |
| GET /export/bulletin | `app/main.py:173–174`; optional cyclone_id. | Timestamped research text template. No issued advisory or stored assessment. |

## Reliability boundaries

The public feed cache and per-event track cache are local to a process. A new instance has no last-good response. A fetch timestamp describes retrieval, not provider issuance. The Node and Python services log some failures but expose no demonstrated provider-level SLO, durable retry queue or per-tenant quota. Inference caching reduces repeated model loading; retries and memory use occur independently in each process. The Vercel validator duplicates part of FastAPI's contract. The unregistered legacy detection request in `frontend/src/main.jsx:143` is a separate source of drift. See [security](08_SECURITY_AUDIT.md) and [deployment](09_DEVOPS_AUDIT.md).
