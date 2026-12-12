# Target system architecture

Use one versioned FastAPI application with explicit domain modules, one PostgreSQL/PostGIS database and a worker using the same release image. React/TypeScript/Vite remains the client. A separate optional PyTorch image isolates research dependencies. This is a target architecture; `server.ts`, Vercel functions and FastAPI currently expose overlapping routes and different capabilities.

```mermaid
flowchart LR
 UI["React and Leaflet"] --> API["FastAPI v1"]
 ID["OIDC provider"] --> API
 API --> DB["PostGIS and durable jobs"]
 API --> OBJ["Private object storage"]
 SCH["Scheduler"] --> WORK["Application worker"]
 WORK --> SRC["Authorized providers"]
 WORK --> DB
 WORK --> OBJ
 DB --> ML["Optional inference worker"]
 ML --> OBJ
 ML --> DB
 WORK --> OUT["Approved alert channel"]
```

**Write path.** Worker validates source rights, records a fetch attempt, stores permitted immutable content, then commits evidence references, normalized records and health in one database transaction. A durable outbox enqueues downstream work only after commit. Orphaned object uploads are collected after a grace period. API reads use accepted snapshots; a parser crash cannot replace the last successful snapshot.

**Repository evolution.** Retain `src/LiveMap.tsx`, `src/gibs.ts`, `src/trajectory.ts`, `app/trajectory.py`, `ml/`, `public/demo-storms.json` and research reports. Introduce `app/api/v1/`, `app/domains/`, `app/adapters/`, `app/persistence/`, `app/jobs/` and future `migrations/`. Workers call domain services rather than legacy HTTP routes. Keep cross-domain writes behind service interfaces and transactions.

**Cutover.** Freeze legacy fixtures. Introduce v1 alongside existing endpoints; shadow-read both with the same fixtures. Switch one client operation at a time. Keep a rollback switch and explicit unavailable states. Deprecate only after caller inventory, parity checks and a migration window. Do not require a local imagery archive. Reconsider service separation when measured queue delay, scaling or ownership warrants it. Acceptance requires the same evidence revision in monitoring, replay and an exported assessment.
