# Database schema proposal

Stage 1 found file storage and process-local caches in `server/gdacs.ts` and `public/`. The following is a logical PostgreSQL/PostGIS schema for future SQLAlchemy mappings and reviewed Alembic migrations. No database currently implements this design.

Use UUID primary keys unless a composite key is specified. FK references must point to immutable revisions where evidence is material. Times are UTC timestamptz. Distinguish observed, issued, valid, received, accepted and generated times. Store canonical knots, hPa, metres, millimetres or km as appropriate alongside original unit, averaging interval and datum. Geometry is WGS84 SRID 4326; use indexed geography expressions for geodesic queries. Reject nonfinite and out-of-range inputs before geometry construction.

| Table(s) | Key fields and relationships | Constraints, indexes and ownership |
|---|---|---|
| organizations, users | Org slug/status, user issuer/subject, created/disabled times | Unique slug and identity pair. Restricted identity metadata. |
| organization_memberships, api_keys | Org/user FKs, role/status; key prefix, verifier, scopes, expiry/revocation | One active membership per pair, unique key prefix. Org-scoped. |
| assets, asset_versions | Org FK, external ID; asset FK, revision, point, type/name, effective interval | Unique org/external ID and asset/revision; GiST point. All tenant references include org_id. |
| data_sources, ingestion_runs | Product, issuer, rights/adapter version, freshness policy; source FK, attempted/ended timestamps, failure code | Shared control data, restricted writes. Index source/time. |
| source_snapshots, feed_health | Source/run FKs, hash, coverage, completeness, received/accepted time; source/scope, state, last attempt/success, snapshot FK, deadline | Indexed source/product revision; health PK (source_id,scope). Retries of identical payloads preserve evidence identity. |
| storms, storm_aliases | Basin, season; provider external ID and storm FK | Provider-specific scoped unique alias. Shared reference. |
| storm_observations | Storm/snapshot FK, observed time, point, wind, pressure, source units, revision | Unique provider-fix revision; GiST point and storm/time index. Unknown metrics nullable. |
| forecasts, forecast_points | Storm/snapshot FK, issuer ID, revision, issued/valid times, supersedes FK, cancellation; per-lead point and intensity | Unique issuer/product/bulletin/revision; points PK (forecast_id,lead_minutes). Check valid time and nonnegative lead. Official origin enforced. |
| satellite_scenes, hazard_layers | Snapshot FK, product/revision, footprint, valid or acquisition interval, object hash; variable/unit/datum/nodata for layers | GiST footprint, validity index; licensed metadata, rights-filtered reads. |
| ml_models, model_versions | Task, model FK, version, digest, manifest, preprocessing version, domain, approval | Unique model/version, immutable approved digest. Platform-scoped promotion. |
| model_predictions | Org, model-version FK, input hash, timestamps, QC, status/result | Unique org/idempotency key, org/model/time index. Tenant upload reference. |
| risk_assessments | Org, asset-version FK, track or hazard revision FK, method/version, level, valid time, quantity/unit or reason | Composite tenant FK; unique input fingerprint per org. Check that level and evidence type match. |
| alerts, delivery_outbox | Org, assessment FK, rule/revision, transition, channel, attempts, retry/ack time | Unique tenant/rule/assessment/transition/recipient/channel. Lease expires for crashed workers. |
| reports, audit_logs | Org, assessment manifest, template/hash, generated time; actor/action/target/decision/time/trace | Org/time indexes, restricted audit writer; separate access to platform events. |

```mermaid
erDiagram
 ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERSHIPS : includes
 USERS ||--o{ ORGANIZATION_MEMBERSHIPS : joins
 ORGANIZATIONS ||--o{ ASSETS : owns
 ASSETS ||--|{ ASSET_VERSIONS : versions
 DATA_SOURCES ||--o{ SOURCE_SNAPSHOTS : supplies
 SOURCE_SNAPSHOTS ||--o{ FORECASTS : supports
 STORMS ||--o{ STORM_OBSERVATIONS : has
 STORMS ||--o{ FORECASTS : has
 FORECASTS ||--o{ FORECAST_POINTS : contains
 SOURCE_SNAPSHOTS ||--o{ HAZARD_LAYERS : supports
 ASSET_VERSIONS ||--o{ RISK_ASSESSMENTS : assessed
 RISK_ASSESSMENTS ||--o{ ALERTS : triggers
 ML_MODELS ||--o{ MODEL_VERSIONS : versions
 MODEL_VERSIONS ||--o{ MODEL_PREDICTIONS : produces
```

Retention remains open (D12). Associate identity records with account closure, evidence with product rights, tenant outputs with contract/deletion schedules, and operational/audit records with approved security policy. Include object versions and backups in deletion planning. Acceptance requires as-known replay excluding a later revision, no cross-tenant FK paths, and round-trip tests on real PostGIS.
