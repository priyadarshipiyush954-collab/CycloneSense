# Enterprise REST API proposal

All new routes use `/api/v1`. Current `server.ts`, `api/predict/trajectory.py` and `app/main.py` remain compatibility boundaries during migration. Use opaque UUIDs, UTC ISO timestamps, GeoJSON longitude first and explicit field units. Org route shorthand below: O = /organizations/{org_id}. Every private call resolves live membership or key scope.

| Method and route | Request → response | Authorization and validation |
|---|---|---|
| GET /auth/login, GET /auth/callback, POST /auth/logout, GET /me | OIDC state/approved redirect → session; identity → memberships | Browser flow, exact redirects, PKCE, nonce/state, CSRF on writes; limit login attempts. |
| GET/POST /organizations, GET/PATCH O | List memberships, approved provisioning request, versioned name change → org | Provisioning policy for create, member reads, admin updates. |
| GET/POST O/memberships, PATCH/DELETE O/memberships/{id} | Invitation or role/version → membership state | Admin; protect last admin and throttle invites. |
| GET/POST O/assets, GET/PATCH/DELETE O/assets/{id} | Filters or external ID, point, type, name → site and immutable version | Viewer reads, analyst writes; validate coordinates, uniqueness, version. Archive referenced versions. |
| GET /storms, GET /storms/{id}/observations, GET /storms/{id}/forecasts, GET /forecasts/{id} | Scope, interval and known_at → eligible storms, observed fixes or issued revisions | Entitled reader; bound interval and page. Return source, coverage, completeness and validity. |
| GET /feeds/health, GET /imagery/scenes | Source/product/region/time → health or licensed scene descriptors | Entitled reader; distinguish scene acquisition from retrieval. |
| GET /research/models, POST O/research/predictions/{task}, GET O/research/predictions/{id} | Task = structure, wind or track; private input reference or timed fixes → 202 job, version and result | Research-enabled analyst for execution; validate pixel, byte, history and concurrency limits. Enforce tenant ownership on reads. |
| POST/GET O/assessments, GET O/assessments/{id} | Asset version, level, evidence revision, valid time → assessment with method, quantity/unit or unknown reason | Analyst creates, viewer reads; verify source rights, interval and geometry support. |
| GET O/alerts, POST O/alerts/{id}/acknowledgements | Time/status or acknowledgement → alert state | Viewer reads, analyst acknowledges; transition idempotently. |
| POST/GET O/reports, GET O/reports/{id} | Frozen assessment IDs and format → job/status/short-lived download | Analyst creates, entitled viewer reads. Limit manifest size and concurrent renders. |
| GET O/audit-logs, POST/GET O/api-keys, DELETE O/api-keys/{id} | Filters or scopes/expiry → cursor page, one-time secret or revoke | Admin, bounded date window; never return key verifier. |

List responses use `{items,next_cursor}`; cursors bind filters and tenant. POST jobs take an idempotency key; reused key with different body gives 409. PATCH takes If-Match; stale versions give 412. Errors use `{code,message,request_id,field_errors?}`: 401 invalid auth, 403 forbidden action, 404 inaccessible resource, 413 too large, 415 wrong media, 422 invalid domain, 429 quota with Retry-After, 503 unavailable required capability. A health query remains readable during an outage. Research prediction POST returns 503/model_unavailable for missing weights, never a synthetic zero.

Enforce tenant and principal quotas separately for reads, writes and heavy compute. Numeric thresholds depend on load tests. Preserve issuer, source class, revision, valid time, freshness and attribution in operational outputs. Acceptance: fixture parity for legacy routes, two-tenant checks on every private route, and contract tests for empty, stale and missing evidence. Migrate client callers per feature with reversible route selection.
