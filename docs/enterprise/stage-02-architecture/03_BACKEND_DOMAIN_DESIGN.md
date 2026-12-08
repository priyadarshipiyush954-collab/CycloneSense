# Backend domain design

Today `app/main.py` mixes health, inference and examples; `server/gdacs.ts` owns a process-local feed cache. Proposed modules below own writes to their records. Readers consume versioned references through domain interfaces. Each request and background job carries an authenticated principal or restricted service identity.

| Domain / tables owned | Inputs → interface → outputs | Dependencies, failure boundary and test |
|---|---|---|
| Identity and organizations / organizations, users, organization_memberships, api_keys | OIDC subject, scoped key or invitation → authorize, change membership, revoke → verified org/role | Fail closed on expired or revoked credentials. Test pooled connections and last-admin protection. |
| Assets / assets, asset_versions | Authorized external ID and lon/lat → register/revise → immutable site version | Role and coordinate validation before write. Reject duplicate/conflicting import; test isolation and concurrent updates. |
| Sources and health / data_sources, ingestion_runs, source_snapshots, feed_health | Fetch receipt and bytes → validate/accept/quarantine → snapshot plus coverage and state | Allowlisted source, source rights and object store. Timeout leaves previous evidence intact. Test retries, partial pages and invalid schemas. |
| Meteorology / storms, storm_aliases, storm_observations, forecasts, forecast_points | Accepted snapshot → resolve identity and append revision → dated fixes or issued track | Source steward resolves ambiguous identity; no merge by name alone. Test corrections, cancellation and late receipt. |
| Imagery and hazards / satellite_scenes, hazard_layers | Permitted product + metadata → catalogue → licensed reference and footprint | Rights and source snapshot required. Reject physical analysis of display tiles. Test nodata and expired references. |
| Research / ml_models, model_versions, model_predictions | Approved digest, inputs → capability/predict → status and method-versioned result | Tenant input access, safe loader, domain checks. Test absent model and nonfinite output. |
| Assessment / risk_assessments | Asset version, evidence revision, time and level → assess → quantity/unit or unknown reason | Spatial and temporal coverage required. Test geometry boundary and reproducibility. |
| Notification / alerts, delivery_outbox | Tenant assessment and rule → evaluate/enqueue/acknowledge → event and delivery status | Check evidence eligibility and current recipient access. Test retries, duplicate events and superseded alerts. |
| Reporting / reports | Tenant assessment IDs → render frozen manifest → status and authorized download | Resolve exact versions and rights again on export. Test rendering failure and expired object link. |
| Audit / audit_logs | Actor, org, resource, action, decision → append → traceable event | Scoped append-only writers; redact raw inputs. Test transaction rollback, query scope and retention. |

Do not grant a module a general-purpose cross-tenant query interface. Shared meteorological metadata still needs product entitlements. Internal API tests should prove that an analyst cannot publish an official advisory or approve model artifacts. [Physical schema](04_DATABASE_SCHEMA.md) · [Public API](05_API_SPECIFICATION.md)
