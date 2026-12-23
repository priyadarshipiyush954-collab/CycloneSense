# Working with CycloneSense

## Operator walkthrough

1. Open /?view=welcome. Explore demo opens a synthetic, page-local portfolio. Sign in opens Saved sites. An unavailable service cannot prove zero storms. Check System Status, source, timestamp and coverage before acting.
2. Use the configured identity provider or an authorized short-lived test bearer. Select the organization and open First site review. Only the owner can save the profile under Organization settings and usage. Check it again after switching workspaces. Refresh progress checks shared records. The limitations acknowledgement resets when leaving.
3. In Coastal Assets add a synthetic port, check latitude and longitude, save and select it. Edit creates a version. Archive removes it from active listings. Use History to play the archived track, and Forecast Lab for matched experimental results.
4. Select GAJA, historical evidence and Screen site. Inspect closest distance, time and gaps. Replay may add a dashed experimental track. Never infer safety, intensity, flood, loss or an official warning. Use the responsible authority for operational decisions.
5. In Alerts and Reports optionally select the assessment, create a distance rule, evaluate and acknowledge the inbox item. No external delivery. Generate and download PDF and CSV in a private location.
6. Owners manage invitations, membership, demo entitlements, monthly usage and recent events in settings. Keep a final owner. Create the least-privileged 30-day key, store the one-time value privately, verify its scope, revoke and confirm denial. Revoke access on departure including keys and provider sessions. Disconnect after testing.

## Developer and administrator reference

Follow the [repository setup](../../../README.md) with Node 24, npm ci --ignore-scripts, Python 3.12 and Docker Compose. Use isolated environments with hash-locked Linux dependencies from requirements/locks. Set CHROMIUM_BIN, run npm run quality and use npm run dev for local UI work. Configure the two Compose files, separate random role passwords, test-only issuer and key, then start PostgreSQL, run the migrate service through 006 and start enterprise and web. Never aim the CI harness at existing volumes. See [CI](../../../.github/workflows/ci.yml) for exact regression commands and [operations](03_CLOUD_INFRASTRUCTURE_CICD_AND_OPERATIONS.md) for profiles and secrets. Submit scoped changes by reviewed PR, require all four jobs and verify deployment exclusions before pushing.

Owners review rate and plan denials before retry. Keep automation off outside isolated tests. Limit the worker role to explicit organization assignments. Check jobs and outbox on failures, pause processing and preserve audit history. Follow [restore procedure](02_PERFORMANCE_BACKUP_AND_DISASTER_RECOVERY.md) after integrity failures.

Development API documentation lives at /docs and /openapi.json on the enterprise service only. Hosted profiles disable both. The following request shapes correspond to the integration tests in tests/enterprise and the synthetic browser run. Use a synthetic analyst or owner bearer and IDs returned by the same organization. Substitute placeholders in a private client. Do not place credentials in history.

```http
Authorization: Bearer <short-lived-token>
X-Organization: <organization-uuid>
Content-Type: application/json

GET /api/v1/assets?limit=25&offset=0
GET /api/v1/storms?limit=25&offset=0
POST /api/v1/assessments

{"asset_id":"<asset-uuid>","storm_id":"<historical-storm-uuid>","kind":"historical","radius_km":250}

GET /api/v1/predictions/<prediction-uuid>
GET /api/v1/alerts
GET /api/v1/reports/<report-uuid>/download
```

Assets return items and more. Storms and alerts return lists. An assessment returns 201 with distance and evidence. Retrieve a saved replay prediction by its own ID. Reports return binary content. Verify source class, freshness and /approvals separately. For managed sessions send X-CSRF on writes. Machine keys allow only configured assets:read, storms:read, assessments:read, predictions:read or reports:read. Paginated lists generally accept limit up to 100 and offset. Reauthenticate on 401, check permissions on 403, handle invisible records as 404, refresh stale versions on 412, correct fields on 422. Respect Retry-After when present on 429 and check /usage and RATE_PER_MINUTE. Preserve request ID on 503. Do not substitute demo records.

## Draft governance and pilot agreement

No named participant, appointed officer, legal entity, contact address or security mailbox is confirmed. Require an approved private security channel and support rota before collecting information. Restrict use to authorized review. Prohibit redistribution, reidentification and automatic evacuation or insurance decisions.

Inventory identity subjects, memberships, invitations, session metadata, private locations, site versions, API key metadata, reports, logs, audit events and backups. Document purpose, authority, access and processor contracts before collection. Hosting, identity, observability and storage providers are candidates only. Review routing and cross-border processing including logs. Counsel must check the [Indian commencement notification](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf#page=2) and [DPDP Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=24), phased effective dates, applicable notices, consent or other permitted uses, rights, breach reporting, grievance handling and sector restrictions. No legal compliance determination.

Report, audit and hosted backup retention periods remain open. Agree separate schedules, hold exceptions and expiry verification before use. Archiving is not deletion. At exit verify requester authority, freeze writes, export authorized records, revoke invitations, sessions and keys, purge eligible rows, versions, reports and objects under reviewed procedure, record restricted hold decisions and expire backup copies. Reapply deletions after recovery and sign off with evidence.

Proposed exercise for one authorized Indian coastal operator within an agreed bounded region. Start with synthetic coordinates. Require written facility authorization, unique names, categories and reviewed WGS84 coordinates before manual entry. Train owner, analyst and viewer on access, stale data and replay. After each update compare provider timestamps, independently check sampled distances against agreed tolerances, reconcile inbox duplicates and reports and verify foreign access denial. Require traceable evidence for each result and no unresolved isolation failures. Log issues privately with request IDs, escalate incidents immediately, review feedback weekly and obtain written exit or renewal. No damage prediction target.

## Manual review checklist

- With keyboard alone traverse navigation, authentication, settings, map alternatives, tables, download controls and disclosure summaries. Verify visible focus, logical return after dismissal, Escape for dialogs where present and no traps.
- At 200% and 400% zoom check wrapping, scrolling, focus visibility and reduced motion. Verify errors are announced by NVDA or VoiceOver, table headers and coordinates read correctly and secret fields are protected.
- Inspect downloaded PDF tags, reading order, headings, language, table headers, units, links, contrast and text extraction. Offer equivalent accessible evidence when needed. Automated checks do not certify accessibility.
