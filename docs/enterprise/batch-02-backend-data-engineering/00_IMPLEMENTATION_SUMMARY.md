# Batch 2 implementation

Base 5f88438880ef769de473194345ff07902a83b607 includes PR #57. [Draft #58](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/58) adds database persistence and manual ingestion behind a distinct FastAPI entry point in the same Python application. The monitoring and research routes remain independent. The existing Vercel build does not host or provision this database.

- Stage 4 adds explicit PostGIS migrations, restricted roles, signed identities, transactional private asset CRUD and the saved-sites workspace. [Schema and access](01_DATABASE_API_AND_TENANT_SECURITY.md)
- Stage 5 adds source registration, immutable local snapshots, revisioned records, read APIs and System Status. [Ingestion](02_DATA_INGESTION_AND_PROVENANCE.md)
- [Runtime and rollback](03_RUNTIME_AND_LOCAL_DEVELOPMENT.md) · [Execution results](04_TEST_RESULTS_AND_LIMITATIONS.md) · [Next decisions](05_STAGE_06_07_HANDOFF.md)

Use only synthetic tenant fixtures. The browser holds access tokens in memory. Reauthenticate after reload to see saved data. The separate demo remains ephemeral and is never used as a recovery response for a failed private operation. No commercial or operational use is approved.
