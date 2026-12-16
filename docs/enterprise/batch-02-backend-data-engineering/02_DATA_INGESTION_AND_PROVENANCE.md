# Ingestion and provenance

Revision 002 registers seven products and adds snapshot_observations plus provider update and pressure fields. Shared records remain distinct by source. The current catalog includes the capped GDACS secondary feed, a separate synthetic GDACS fixture, the pinned NOAA IBTrACS historical subset, IMD/RSMC as an advisory candidate, NASA GIBS display imagery, and INCOIS and Copernicus Marine candidates. Only GDACS and the tracked history have import adapters. Rights and authorization are pending and operational eligibility is false for every row.

After the [Compose bootstrap](03_RUNTIME_AND_LOCAL_DEVELOPMENT.md) run the following from the repository root.

```bash
docker compose run --rm importer run --source gdacs-demo --input gdacs.json --dry-run
docker compose run --rm importer run --source gdacs-demo --input gdacs.json
docker compose run --rm importer run --source ibtracs
docker compose run --rm importer status
```

The underlying entry point is python -m app.enterprise.ingest. Run prints a JSON run ID, source, accepted, inserted, rejected and failure and returns nonzero on failure. Invalid batches are quarantined as a unit. For parse errors the rejection counter represents one rejected payload, since its record count is unknown. Transport failures have no rejected rows. An inaccessible database cannot record its own outage. A failed publication savepoint rolls back scientific rows while the attempt and prior accepted pointer survive.

The optional live command is docker compose run --rm importer run --source gdacs. Obtain source authorization first. No external schedule was activated. A local scheduler may invoke the same one-shot command with the Compose project directory and protected environment. A per-source transaction advisory lock serializes runs. HTTP is limited to a fixed GDACS search, three attempts, eight-second I/O timeout, bounded streaming, 2,000,000 bytes, exponential backoff with jitter and bounded Retry-After. An excessive retry interval defers to a future invocation.

Raw bytes are SHA-256 addressed in a private Linux directory under SNAPSHOT_DIR. Exclusive creation and rehashing detect altered files. The importer never follows a final symlink. Use trusted parent directories and back up the database and volume together. The filesystem cannot transact with PostgreSQL. An interrupted run can leave an unreferenced file. S3 and automated retention are deferred.

The historical fixture public/demo-storms.json is pinned to aca23d8217aec30f4fe404adb18e843701a779ea90fb71b55ca9264992fe3a89. Its own metadata supplies UTC, one-minute wind, kt and hPa. NOAA release revision is unknown. GDACS modification time stays separate from issue and observation times. Product-wide issue time is unknown. Original wind is preserved, known km/h and m/s convert to knots, unsupported units retain a null canonical intensity. Provisional input screening rejects nonfinite positions, coordinates outside WGS84 ranges, known winds outside 0–300 kt and pressures outside 700–1100 hPa. These checks confer no scientific validation.

Deduplication uses product, external storm ID, fix key and normalized fingerprint. Historical fixes use UTC time. GDACS uses the event centroid and retains episode and update metadata. Conflicting records in a single batch, ambiguous changes, older revisions and superseded content cannot replace accepted evidence. Same inputs link to existing observations. Access all revisions through authenticated GET /api/v1/storms, /storms/{id}, /storms/{id}/observations and /storms/{id}/forecasts under the same prefix. Forecast lists are empty until actual forecast records exist. No forecast importer or new inference was introduced.

GET /api/v1/sources and /api/v1/feed-health expose registry and status metadata, never raw paths or tokens. The UI shows the last accepted snapshot ID and latest run counts separately. Health is calculated on read. No attempt means unknown. Failure without evidence means unavailable. Expired evidence is stale. Failure with recent evidence or incomplete coverage is degraded. Only a fresh, complete, absence-capable product can establish zero. The historical archive has no live deadline and cannot establish current activity. The independent monitoring endpoint is unchanged.
