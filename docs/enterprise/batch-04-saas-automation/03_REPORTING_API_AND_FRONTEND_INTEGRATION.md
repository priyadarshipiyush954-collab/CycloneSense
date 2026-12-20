# API and workspace inventory

The enterprise FastAPI schema at /openapi.json describes request parameters under /api/v1. Existing storm, model, assessment, asset and organization reads remain available. The active organization comes from membership and X-Organization. Client-provided IDs cannot grant membership.

| Area | Methods and paths |
|---|---|
| Sign-in | GET /auth/login, /auth/callback, /auth/session and POST /auth/logout |
| Organization | PATCH /organizations/{org}, GET /organizations/{org}/members, PATCH or DELETE /organizations/{org}/members/{id} |
| Invitations | GET and POST /invitations, POST /invitations/accept, DELETE /invitations/{id} |
| Controls | GET /entitlements, /usage, /audit-logs and /approvals |
| Machine access | GET and POST /api-keys, DELETE /api-keys/{id}, POST /api-keys/{id}/rotate |
| Screening | GET and POST /alert-rules, GET and PATCH /alert-rules/{id}, POST /evaluate |
| Events | GET /alerts and /alerts/{id}, POST /alerts/{id}/acknowledge or /resolve |
| Operations | GET and POST /notification-channels, GET /jobs, /jobs/{id}, /scheduler/status |
| Reports | GET and POST /reports, GET /reports/{id} and /reports/{id}/download |

The channel write updates the selected isolated sink. Disable a rule or sink to retain history. Evaluation runs only for authorized writers. Jobs are owner-only. Machine scopes are assets:read, storms:read, predictions:read, assessments:read and reports:read. Nested machine routes are denied except report downloads.

Coastal Assets includes organization selection, usage, member management, one-time invitations, key lifecycle and audit. Alerts and Reports separates existing synthetic exports from authenticated evidence. Select a saved screening, set a distance rule, evaluate due rules and inspect the inbox. System Status shows identity configuration and separates authenticated job and outbox status from public services.

ReportLab generates PDF. CSV preserves numeric values and quotes formula-leading text. Supported report kinds are screening, historical and summary. The summary bounds each section at 100 records. Historical selection is limited to 400 fixes. The renderer checks a six-second budget between rows and enforces a 2 MB ceiling. Generation is synchronous. Failed transactions leave no generated record. Downloads verify tenant, UUID, checksum and type before returning a private attachment with a generated name. PostgreSQL stores the bytes and evidence links. Report history is frozen as generated. Review data retention, PDF font coverage and print accessibility before wider use.
