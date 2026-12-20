# Execution ledger

Local Windows checkout started clean at 5f88438. The host lacked Docker and PostgreSQL. Local checks included FastAPI schema generation in an isolated Python 3.12 environment, unconfigured health 200 and ready/assets 503, npm.cmd run typecheck, npm.cmd run lint, Python compileall and adapter dry runs (160 retrospective fixes, one synthetic event). Database acceptance used actual Linux PostGIS in GitHub Actions.

[Stage 4 CI 49489817045](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49489817045) at 13c379f passed all four jobs after [the first migration attempt](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49489515894) caught a reserved SQL identifier. Explicit migration twice against a clean Compose project, Python integration tests, browser create and reload, API restart, edit and archive, database outage and recovery, and unconfigured identity rejection passed. Four enterprise tests included 30 interleaved reads for two tenants, foreign ID lookups, write and archive denial, membership spoof rejection, viewer restrictions, signature/expiry/audience/issuer failures, stale updates, paging, constraints, rollback, RLS and GiST checks.

[Initial ingestion run](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49737044275) passed 18 enterprise tests, then exited on a correctly rejected older fixture after a correction. The CLI and revision test now use distinct event identifiers.

[Implementation CI 49737435189](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49737435189) at f6810ef executed the following checks.

| Check | Evidence |
|---|---|
| Enterprise | 18 passed including the prior four, one deprecation warning. Real PostGIS upgrade through 002 and repeat bootstrap, both browser persistence passes and import count rendered in System Status |
| Pipeline | Six historical storms, 160 initial fixes. CLI repeat accepted 160, inserted 0, rejected 0. Independent synthetic CLI event accepted 1, inserted 1, rejected 0. No live request |
| Failure controls | Mock timeout and Retry-After, duplicate publication by three concurrent callers, invalid JSON/schema/time/position/units, corrupt raw file, revision correction and old revision rejection, forced SQL failure, prior snapshot retention and recovery |
| App | npm ci, npm ls and npm run quality passed. 86 web tests, 6 component flows, 6 keyboard checks, 6 dashboard scans, 15 offline browser scenarios, 9 workspace journeys at two widths, 5 expected negative-control failures. Lint, type checking and production build passed |
| Python | pip checks and file-symlink regression passed. 218 passed, zero skipped, one deliberate real Model A deselection, five warnings |
| Docker | Monitoring and research images built locally on the runner. Both passed non-root, readiness, shutdown and restart checks. 16 browser scenarios passed including the container-backed case |

Suites overlap. The enterprise service is built separately without research packages. The CLI and library tests use disposable storage. Legacy container checks count 15 repeat scenarios plus one research capability case. Automated axe results cannot certify screen-reader or device support. Test signing keys do not establish production OIDC readiness. No live feed availability, scientific approval, backup restoration or hosted compatibility is inferred.
