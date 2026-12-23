# Infrastructure and operations

## Candidate topology

Keep Vercel for static UI and existing functions. The Node monitoring image is an alternative server for monitoring routes. Keep private data off static origins. Use [same-origin rewrites](https://vercel.com/docs/rewrites) to the approved HTTPS enterprise API for /api/v1/* with cache bypass, intact cookies and request IDs. Test callback, CSRF, logout, CSP and no shared cache across tenants. CI builds with an invalid placeholder destination in a separate temporary candidate directory. Review the generated vercel.json before integration. Never promote that placeholder. Only public addresses belong in VITE variables. The optional research container is private and independently removable.

Prefer [Render workers](https://render.com/docs/background-workers) alongside the API for a small pilot subject to [extension checks](https://render.com/docs/postgresql-extensions). [Singapore](https://render.com/docs/regions) requires cross-border approval and measured Indian latency. Compare an India-region AWS stack with [RDS PostGIS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.PostgreSQL.CommonDBATasks.PostGIS.html), private containers and S3 if residency requires it. Verify exact PostgreSQL 16 and PostGIS 3.5 availability, privileged extension install, role creation, forced RLS and definer privileges including BYPASSRLS requirements before selection. Reject incompatible plans. Use direct or session connections with verify-full TLS and a trusted CA. Reserve up to eleven connections per API process plus worker, migration and recovery headroom. Exercise isolation after pool reuse. Never run the API as migration owner.

Use [Auth0 code flow with PKCE](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow-with-pkce) or a compatible managed issuer. Verify exact issuer including slash handling, RS256, dedicated audience, same-authority discovery and keys, registered HTTPS PUBLIC_ORIGIN plus /api/v1/auth/callback. Logout clears the application session. Confirm provider logout policy separately. Separate tenants, secrets and callbacks per environment.

Use [.env.example](../../../.env.example) as a key inventory. Development, test and demonstration use isolated data. Staging and production validate hosted API configuration at import. Inject DATABASE_URL for cyclone_api, separate WORKER_URL, restricted MIGRATION_URL and INGESTION_URL only into their own tasks. Set OIDC_ISSUER, OIDC_AUDIENCE, OIDC_CLIENT_ID and OIDC_CLIENT_SECRET via a secret manager. Disable fixture credentials, SMTP, scheduling and external delivery. Rotate by creating replacement versions, canarying, draining old sessions and revoking previous values. Verify no values enter CI logs.

Reports remain database-backed. Source snapshots need durable private storage. PrivateManifests is an optional injected S3-compatible adapter for small manifests only. Require tenant-authorized UUID paths, encryption, conditional creation, retention tags, checksum verification, scoped IAM and lifecycle rules. Test each operation before considering [R2](https://developers.cloudflare.com/r2/pricing/) as an alternative. Mock tests do not prove provider compatibility. No public bucket or automatic archival.

## Budget scenarios

Planning USD/month on 23 December 2026. [Render pricing reference](https://render.com/articles/render-vs-aws-amplify-pricing-the-cost-of-an-always-on-worker), [Vercel plans](https://vercel.com/pricing) and R2 Standard at $0.015/GB. Reprice before approval including 2027 changes. Totals are unverified scenarios. Identity, logs and backup columns are allowances. Excludes tax, labor, premium support, domains, data licenses, high availability surcharges and excess operations.

|Profile|Frontend + workspace|Compute|DB + disk|Objects|Transfer|Identity|Monitoring|Backups|Total|
|---|---|---|---|---|---|---|---|---|---|
|A synthetic, research off|existing + 0|1 × 7|19 + 3|0|within allowance 0|fixture 0|local 0|ephemeral 0|29|
|B pilot|20 + 25|API and worker 2 × 25|40 + 6|20 GB 0.30|25 GB 0|25 users 25|15|7 days 10|191.30|
|C future|20 + 25|two API, worker, monitoring and research 5 × 25|75 + 30|200 GB 3|125 GB 15|250 users 100|75|30 days 50|518|

Disk assumptions 10/20/100 GB at $0.30. Transfer assumes 25 GB included on Pro then $0.15/GB. Confirm standby, PITR, validated services and approved sources separately for C.

## Release and response

CI checks builds, scans, migrations, Compose and recovery. Match /release.json commitSha to /api/v1/release commit, build time, version, schema 006, policy and lock digest against the candidate manifest and inventory. Archive image digests separately. [Release Compose](../../../compose.release.yml) requires locally available reviewed images. Worker is opt-in. Publication and deploy jobs are disabled in candidate CD. Keep branch exclusions and review provider auto-deploy before any merge.

Forward structured stdout to a private managed log drain or OpenTelemetry collector. Aggregate status, duration and service only. Keep request IDs for restricted traces. Suppress raw query strings and tokens at the proxy. Owner-only /api/v1/metrics combines per-process HTTP counts and pool usage with organization job and queue data. Collect each replica separately. Check /api/v1/ready, feed-health, models and worker heartbeat independently. No hosted collector connected.

Provisional triggers for the duty engineer, no SLA. Review availability below 99.5% monthly, p95 above 1 s for five minutes, rising 429 or report errors, two readiness failures, heartbeat older than 30 s, any failed jobs or growing backlog across two intervals, stale feeds, backup age over one hour or missing restore drill. Record UTC, release, impact and recovery evidence. Escalate to the responsible service owner and require independent verification before reopening.

|Incident|Containment and recovery|
|---|---|
|Database or migration|Stop writes and worker. Inspect TLS, pool, locks and Alembic head. Restore verified snapshot in isolation if incompatible. Recheck RLS.|
|Identity outage|Fail closed. Check issuer, clock, keys and callback. Retest login and logout.|
|GDACS outage|Keep count unknown, show last timestamp, inspect provider status and validate fresh evidence before clearing.|
|Research or artifact failure|Disable inference. Verify digest and custody against the pinned manifest, restore approved image and rerun replay.|
|Worker or backlog|Pause consumers, inspect leases and retry budget. Restart one instance and verify deduplication before draining. Keep external delivery off.|
|Report failures|Check quotas, DB and checksums. Regenerate only after checking existing records and permissions.|
|Credential compromise or tenant exposure|Isolate affected routes, revoke sessions and keys, rotate credentials, preserve restricted audit evidence, escalate to security and counsel for notification decisions and repeat two-tenant tests.|
|Failed release|Stop traffic, restore paired frontend and API digests with compatible schema. Follow [recovery](02_PERFORMANCE_BACKUP_AND_DISASTER_RECOVERY.md) if necessary, then rerun smoke checks.|
