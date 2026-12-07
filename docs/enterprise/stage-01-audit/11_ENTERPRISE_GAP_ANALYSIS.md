# Enterprise gap analysis and maturity scorecard

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

Scores describe evidence at the audited revision. Scale: 0 missing, 1 prototype, 2 partially implemented, 3 functional, 4 production-ready with supporting evidence, 5 enterprise-ready with supporting evidence. A working isolated operation does not demonstrate readiness of its subsystem. Deployment performance, actual provider SLAs and production perimeter controls are **not assessed**. No aggregate certification is implied.

| Area | Score | Current evidence | Gap, risk and next improvement | Dependency / complexity |
|---|---:|---|---|---|
| Frontend and enterprise UX | 2 | Dashboard, charts and replay in `src/App.tsx`. | High: empty-array fallback can display zero during outages. Carry availability to each panel; then add a portfolio view. | Feed contract / M |
| Backend architecture | 2 | Shared trajectory engine with Express, Vercel and FastAPI wrappers. `app/trajectory.py:601`. | High: runtime-specific limits and availability. Define one contract per supported feature. | Runtime profile / M |
| Enterprise API | 1 | Research prediction routes, Pydantic shapes; no customer credentials or versioning. `app/schemas.py`, `server.ts`. | High: unversioned contracts and no quotas. Publish versioned responses and per-caller controls. | Identity, contract / M |
| Data engineering | 2 | Chip builder, storm splits and temporal evaluator. `data/build_dataset.py`, `scripts/evaluate_temporal_2024plus.py`. | High: unresolved original indexes, rights and as-issued provenance. Record source versions, rights, hashes and revisions. | Source custody / M |
| ML reliability | 2 | GRU artifacts, wind postprocessing and saved predictions. `models/`, `ml/wind_inference.py`. | High: absent wind artifact and sparse extremes. Verify the manifest and establish an independent test protocol. | Weights and labels / L |
| Scientific validation | 1 | Lead metrics and persistent-motion baseline in `models/bob_trajectory_metrics.json`. | High: selected on five validation storms. Compare frozen forecasts by event, lead and basin; measure interval coverage. | Independent cases / L |
| Geospatial intelligence | 2 | Track display and partial coastline index. `src/LiveMap.tsx`, `app/trajectory.py:202`. | High: no versioned physical hazard footprint. Preserve source units, geometry and issue/valid times. | Authorized hazard source / L |
| Asset management | 0 | No asset store or routes in `server.ts` or `app/main.py`. | High: no site-level assessment. Implement tenant-owned point assets as a first use case. | Identity and spatial storage / L |
| Authentication | 0 | Public API handlers. `api/`, `app/main.py`. | High: no customer identity. Establish authenticated sessions or API identities for private operations. | Identity provider decision / M |
| RBAC | 0 | No route permission checks in application inventory. | High: define and enforce reader/admin actions with denial tests. | Authentication / M |
| Multi-tenancy | 0 | No tenant-scoped persistence or requests. `app/schemas.py`. | High: create isolation boundaries before importing customer assets. | Identity and data model / L |
| Alerts and delivery | 0 | GDACS alert colours displayed in `src/App.tsx`. | High: no rules, delivery or acknowledgement. Deduplicate notifications and store delivery history. | Validated exposure events / M |
| Reports | 1 | Demo bulletin and GeoJSON in `app/main.py:168–174`. | High: no reproducible customer report. Generate from a versioned assessment and source record. | Historical persistence / M |
| Security | 1 | Some validation and safe NumPy loading, but unrestricted torch fallback. `ml/trajectory_model.py:194`. | High: protect artifacts and bound inference resources. | Artifact owner, runtime limits / M |
| Observability and recovery | 1 | Health routes and failure logs in `server.ts`, `app/main.py`. | High: no demonstrated freshness SLO, rollback or restore. Track ages and failures; rehearse recovery once durable state exists. | Runtime and storage decisions / M |
| Testing | 2 | 21 tracked test files; five local checks passed. | High: release workflow omits meaningful suites. Establish offline tests and enforce them. | Locked environment / M |
| Deployment | 1 | Multiple configurations; Python image references absent artifact. `Dockerfile.python`. | High: choose a profile and prove build and startup from clean inputs. | Artifact manifest / M |
| Documentation | 2 | `docs/`, root audits and historical reports. | Medium: some claims describe old configurations. Tie capability statements to revision and verification. | Supported profile / S |

Prioritize source truthfulness, artifact custody and reproducibility before handling enterprise data. No evidence currently calls for distributed streaming or independent microservices. [Backlog and acceptance criteria](12_PRIORITIZED_BACKLOG.md)
