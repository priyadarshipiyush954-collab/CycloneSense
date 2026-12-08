# Architecture decisions and open decision register

These recommendations extend the current split React/Node/Python implementation in `server.ts`, `app/main.py`, `api/` and `src/`. They describe a proposed target. Decision owner entries below are accountable **roles**, not appointments.

| ADR | Options and recommendation | Trade-off, risk and reconsideration condition |
|---|---|---|
| A01 | Choose a modular monolith with shared worker code over microservices for one small team. | Shared release cadence; split only after measured scaling or independent ownership needs. |
| A02 | Choose PostgreSQL/PostGIS and SQLAlchemy/Alembic over files and a separate spatial service. | Migration/backup expertise required; revisit raster strategy after representative benchmarks. |
| A03 | Separate static React and versioned FastAPI contracts while preserving legacy routes. | Temporary duplication; retire adapters after verified usage and compatibility window. |
| A04 | Keep immutable source revisions and explicit freshness over overwriting latest state. | More storage; reference-only archival where copying is restricted. Revisit when rights change. |
| A05 | Store large artifacts remotely by digest over bundling research datasets in every image. | Cold starts; add a bounded cache when measured latency warrants. |
| A06 | Keep official and research series independently addressable over blending or silent fallback. | More visible uncertainty; comparisons require aligned timestamps and scientific sign-off. |
| A07 | Use membership checks plus RLS over browser-only filtering or per-customer databases. | Policy complexity; consider dedicated databases if required by contract or measured isolation needs. |
| A08 | Choose small container deployment, DB jobs and static hosting over Kubernetes/Kafka. | Limited scalability per process; reconsider on sustained queue lag or contractual availability evidence. |
| A09 | Gate four risk levels independently over a composite risk score. | Narrower initial offering; expand only with validated physical inputs and customer outcomes. |

## Open and provisional decisions

| ID / status | Decision or working assumption | Responsible role | Dependencies and evidence required for acceptance |
|---|---|---|---|
| D01 Open | First pilot operator unconfirmed | Product lead | Operator agreement and named analyst with a documented use case. |
| D02 Candidate | Paradip Port, Odisha, candidate site only | Pilot lead | D01 and permission for exact site geometry; operator confirms workflow and scope. No partnership implied. |
| D03 Candidate | IMD/RSMC New Delhi national bulletin as authoritative advisory product | Source steward | D08; authorized delivery, issuer/revision identifiers and accepted correction/expiry fixture. |
| D04 Open | Scientific owner not appointed | Product sponsor | Named accountable reviewer accepts responsibility for eligibility and model/hazard promotion. |
| D05 Open | Scientific operating domain not approved | Scientific reviewer | D04; sign off basin, input cadence, units, acceptable age, abstention rules and validation protocol. |
| D06 Open | Model A artifact custodian unconfirmed | ML lead | Approved custodian supplies provenance, trusted digest, artifact and compatibility evidence. |
| D07 Open | Original dataset custodian unconfirmed | Data lead | Authorized access to versioned indexes, provenance, hashes and reconciled storm partitions. |
| D08 Open | Commercial source-product rights unverified | Licensing lead | Per-product written terms for ingest, caching, display, derived use, retention and redistribution; record attribution. |
| D09 Provisional | Monthly availability target 99.5% | Service owner | Define measured journey, denominator, exclusions and independent freshness metrics; approve cost and observed pilot performance. |
| D10 Provisional | RTO 4 hours | Operations owner | Timed isolated restoration of API, database and evidence objects with measured functional recovery. |
| D11 Provisional | RPO 1 hour | Data operations owner | Verify backup interval and replay gaps during restore; reconcile object and database versions. |
| D12 Open | Retention policy subject to source rights, customer requirements and legal review | Privacy and licensing leads | D01/D08; approve schedule by data class, deletion/export process, holds, backup expiry and restoration controls. |

A demo, successful HTTP fetch or signed-off architecture document closes none of D01–D12. Record a decision date, reviewer, evidence link, conditions and review date before changing status. [Stage 1 handoff](../stage-01-audit/13_STAGE_02_HANDOFF.md).
