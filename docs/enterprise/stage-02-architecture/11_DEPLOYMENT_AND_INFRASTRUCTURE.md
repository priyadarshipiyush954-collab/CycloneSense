# Deployment and infrastructure

Current profiles differ: Vercel runs a minimal Python trajectory function and a 503 wind handler; `Dockerfile.python` copies absent wind weights and omits assets needed for full trajectory behavior. The root Node image omits dev dependencies while `server.ts` imports Vite. CI configuration is not evidence of a successful release.

**Reference runtime.** Build one pinned FastAPI application image for HTTP and a worker process, plus an optional restricted inference image. Serve the built React client from a static host. Use PostgreSQL with verified PostGIS support, private S3-compatible object storage, a scheduler and a durable DB job/outbox table. Vercel may host static assets. Keep full PyTorch out of the default static/serverless profile. Gate optional features on capability checks. No model or dataset download is required on startup for the monitoring profile.

| Environment | Isolation and data | Exit evidence |
|---|---|---|
| Development | Compose, disposable DB and small licensed/synthetic fixtures, object store emulator, no production secrets | One documented profile starts and replays a fixture without pulling a large dataset. |
| CI | Ephemeral DB and object storage, offline provider fixtures and test identity | Reproducible image, genuine tests and runtime smoke at the built digest. |
| Staging | Same immutable images as production, separate identity client, DB, bucket and keys | Smoke asserts revision, freshness, inference availability and restore behavior. |
| Production pilot | Static host, small app/worker deployment, managed DB/backups, private object store; scale worker concurrency within quotas | Release record includes SHA, image digest, schema revision, capability manifest and rollback target. |

**Cost and failure assumptions.** No priced vendor commitment. Start with capped concurrency, lifecycle rules for permissible objects and on-demand research compute. Measure storage, egress, DB growth, queue age and regional latency before adding services. Object storage holds large archives, while local caches are bounded and digest verified. A storage outage must block publication of incomplete snapshots. Use separate liveness and capability readiness checks so a missing optional model cannot take monitoring offline.

Provisional planning targets: **99.5% monthly availability**, **4-hour RTO**, **1-hour RPO**. Measure monitoring API availability separately from provider freshness. Define the denominator, maintenance rules and dependencies before approval. Configure backup/PITR and object retention to support the proposed RPO, then time a restore and verify referenced objects. These are untested assumptions, not SLAs. Roll back to prior image/feature flags, using backward-compatible additive schema transitions. Separate approvals govern production deployments.
