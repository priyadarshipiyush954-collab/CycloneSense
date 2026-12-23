# Bounded performance and recovery

[Rehearsal implementation](../../../scripts/rehearse.py) runs only in the dedicated disposable Actions project. The enterprise job creates two authenticated synthetic tenants plus a migration sentinel. The load phase follows the browser workflow. Each level sends four cycles of nine operations: public monitoring health, signed asset list, scoped asset list, historical screening, replay prediction, due rules, PDF and CSV summaries and a deliberately unauthorized foreign asset lookup. One HTTP client shares a connection pool. A correct 404 is counted separately in interpretation. No live provider is contacted. Tests outside this loop check 429 handling, three admissions from ten attempts at a limit of three and two admissions from eight key creations with two slots.

[Stage 10 CI](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51261211244), Ubuntu 24.04 hosted Linux, 15.33 GiB visible to Docker. Each level validated 32 positive responses and four expected denials, with no unexpected errors or 429s.

| Clients | Requests | Seconds | Median ms | P95 ms | Requests/s | Sampled DB connections |
|---:|---:|---:|---:|---:|---:|---:|
|1|36|0.617|9.45|70.58|58.37|8|
|5|36|0.367|40.05|115.24|97.97|8|
|10|36|0.477|86.70|251.19|75.53|8|
|20|36|0.430|174.80|297.91|83.67|10|

Docker sampled research 248.1 MiB / 0.19% CPU, enterprise 77.32 MiB / 0.16%, PostgreSQL 85.61 MiB / 3.14% and web 43.68 MiB / 0.03%. Eight evaluations completed in 67.04 ms and four worker ticks in 50.27 ms. Backup took 0.435 s for a 292,190-byte dump and seven source objects. Restore and integrity checks took 0.779 s. Total restore through runtime verification took 2.211 s. Recovered counts included 11 assets, 16 versions, 18 predictions, 29 assessments, four alerts, four outbox rows, 40 reports, 143 events and 16 legacy audit records.

Sampling is not a peak measurement. There are too few samples for meaningful p99 or capacity extrapolation. End-to-end report requests include authorization and persistence. Under the bounded burst, latency increases with contention. Do not scale the pool or add replicas without measuring database limits and realistic tenant workloads.

## Procedure

Run bash scripts/check_enterprise.sh through the enterprise CI job. Never target a shared database. The script calls python -m scripts.rehearse with generated test credentials. Quiesce worker activity and finish writes before dumping. The CI harness uses a custom-format pg_dump, collects each source object by its DB checksum, encrypts the dump, blobs and manifest with an ephemeral Fernet key, then verifies and restores to a fresh rehearsal database in the same cluster. The manifest records time, Git and schema identity, record counts, digest, test secret version and one-day retention ceiling. Temporary files and keys are discarded after verification. This proves mechanics only. It does not provide a durable backup service.

Restore requires the matching revision and cluster roles. Verify hashes and PostGIS geometry, reconcile table counts and verify every report digest. Purge login flows and sessions, revoke keys and close invitations before reopening. Start an isolated enterprise container against the restored database. Exercise readiness, report access and foreign tenant denial, audit, approval state, worker claim and duplicate prevention. The restored worker uses a separate database URL. The existing cluster, Docker images and credentials are reused. A regional outage, point-in-time recovery, hosted key recovery and concurrent writes were not simulated.

For a real recovery, require an approved encrypted off-site store with immutable retention, separate key custody, independently backed-up role definitions and restore drills on a fresh host. Define retention and schedules before storing any real records. Never commit backups. Record the last successful backup and restored transaction horizon. Four-hour RTO and one-hour RPO are provisional objectives only.

## Integrated candidate

[Run 51264589241](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51264589241) tested branch 6bb8349 with PR checkout b81ead7883de8aec749ead4847adfb0dabc96ab9. Linux Docker image inspect sizes in bytes were monitoring 246,696,282, enterprise and worker each 232,013,825 (shared build), research 1,112,691,943. Vite JS 451.21 kB or 139.32 gzip, CSS 54.03 or 15.90 gzip, excluding fonts and data. One Compose web and enterprise start through health took 15.759 s. PostgreSQL took 3.50 s from Started to Healthy. Two health timings each for monitoring and research were 0.027/0.279 and 1.290/3.295 s respectively.

Single-client medians over four requests each in ms were health 1.26, assets 10.36, scoped list 11.72, assessment 17.43, replay inference 110.25, rule evaluation 11.77, PDF 28.75 and CSV 19.47. Four worker ticks took 57.32 ms total. The 1/5/10/20 client runs achieved 37.53/56.86/54.86/48.64 requests per second with p95 110.41/253.24/306.15/525.99 ms. All 144 outcomes matched expectations. Highest sampled memory was research at 247.9 MiB. Backup took 0.657 s for 286,383 bytes plus seven objects, restore checks 1.204 s and restored runtime verification 3.302 s from restore start. Counts matched the earlier rehearsal.
