# Testing and validation strategy

The audit recorded five passing Python unit tests in `tests/test_api.py`. The full pytest suite was unavailable; `npm run test:web`, typecheck and build lacked local executables. The lint command in `package.json` only echoes success. No browser, production behavior, model availability or CI success can be inferred. [Stage 1 execution ledger](../stage-01-audit/10_TESTING_BASELINE.md).

| Gate | Test design | Acceptance and evidence |
|---|---|---|
| Python and API | Unit tests for conversions and state transitions, contract tests against FastAPI plus legacy adapters, fixed UTC clock, bounded fixtures | Invalid inputs return stable typed errors; legacy callers retain documented fields; missing data stays null. |
| Feed reliability | Cold failure, stale cache, partial pagination, invalid schema, late correction, cancellation and recovery | All panels and API preserve scope/validity. No outage fixture reports confirmed zero. |
| Database and security | Real PostGIS instance, application-role credentials, two organizations, concurrent edits, job retries | Isolation across joins, queues, download tokens and pooled sessions; duplicate import and outbox retry do not duplicate records. |
| Spatial and hazard | Reference geodesic points, dateline, boundary polygon, out-of-coverage, incompatible units/datum, expired layer | Within science-approved tolerances for eligible cases. Unknown hazard distinguished from physical zero. |
| Artifact and science | Safe test artifacts, wrong digest/version, missing input, nonfinite output; separate frozen storm-disjoint evaluation | No unsafe load or substitute forecast. Report per-storm and per-lead results with sample count, baseline and source time. Promotion needs independent review. |
| Frontend | Real lint, TypeScript, Vite build, component tests for all states, keyboard/mobile and browser E2E | A broken type, lint violation or enabled capability with a missing asset fails the relevant gate. |
| Runtime and recovery | Build pinned images, start as production role, replay events, rollback image and restore DB/object references | Retain release SHA/digest, redacted logs, test outcomes and unresolved exceptions. Recovery targets require timed evidence. |

Pull requests should run offline deterministic checks that cannot silently pass without tooling. Use a separate opt-in pipeline for large model evaluations; test fixtures do not require production credentials or network data. Block promotion if a required suite did not run. Release gates for new tenant and spatial features apply when those features are introduced; their absence must not be disguised as passing foundation tests. Stage 2 creates no new test or CI code.
