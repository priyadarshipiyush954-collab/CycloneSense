# Release decision and handoff

**Hold all external releases.** The [matrix](../../../release/readiness.json) separates isolated engineering evidence from hosted, scientific and commercial decisions. All external owners are unassigned. Assign accountable people before accepting the records below. A reviewer must verify each evidence item against the exact proposed release.

|Blocked capability|Decision and next evidence required|
|---|---|
|Infrastructure and routing|Approve provider, regions, processors, spend cap and service boundaries. Record access review, DNS control, valid TLS and topology.|
|Database and storage|Provision authorized private services, prove extension and role compatibility, private ACLs, encryption, object retention and independent restore.|
|Identity and hosted UI/API|Register the issuer and approved callbacks. Capture redacted PKCE, session, cross-tenant denial, Vercel rewrite, cache and release smoke results.|
|Scientific release|Appoint an independent scientist. Sign the operating domain and matched evaluation on authorized observations with leakage audit.|
|Model A|Establish custody, license, checksum and secure handoff before any separate load authorization.|
|Sources and redistribution|Obtain source-by-source ingestion, retention, derivative, display and commercial permissions.|
|Physical hazard|Obtain authorized grids with validated units, resolution, coverage, time, datum and uncertainty against observations.|
|Vulnerability and loss|Obtain separately licensed engineering damage records and economic outcomes. Validate both independently by domain.|
|Pilot and privacy|Select a consenting participant. Approve geographic scope, legal terms, processing, retention, deletion and incident response in writing.|
|Operations and delivery|Name support and security contacts, rehearse escalation, obtain recipient consent and approved channels. Authorize live scheduling independently.|
|Production|Collect signed go/no-go, rollback authority, approved digest list and capability allowlist after all applicable checks.|

## Future operator sequence

Do not execute on this branch. Record evidence and abort on any missing prerequisite. Use an isolated staging environment first.

1. Obtain written owner approval for the specific environment and actions.
2. Confirm budget, region and spend controls.
3. Verify source rights, commercial terms and applicable privacy review.
4. Provision approved PostgreSQL and verify PostGIS availability.
5. Configure restricted roles, grants, CA trust and connection limits.
6. Configure provider discovery, callback, audience and logout policy.
7. Provision private storage and verify cross-tenant denial and retention.
8. Mount separate secrets and set reviewed profile values.
9. Create and independently restore a verified encrypted backup.
10. In a dedicated migration job run `python -m alembic upgrade head` then `python -m alembic current`. Require 006 and recheck RLS.
11. Load approved digest locally. Validate `docker compose -f compose.release.yml config -q` then start the enterprise service with `docker compose -f compose.release.yml up -d --wait enterprise` behind the approved proxy.
12. Start the reviewed monitoring image if required. Check /api/health.
13. Only if separately authorized, start private research and verify capability restrictions.
14. Build frontend at the approved revision with RELEASE_SHA set. Run `python scripts/package_release.py "$CANDIDATE_DIR" "$ENTERPRISE_ORIGIN"` with a fresh directory. Review routes and headers, configure Vercel for the authorized environment and verify HTTPS.
15. Test sign-in, expiry, logout and invalid tokens.
16. Test two synthetic tenants, RLS, role changes and revoked keys.
17. Verify API connectivity, CORS, cookies and no shared caching.
18. Compare manifest hashes, image digests, schema and release endpoints.
19. Check readiness, redaction, worker state, metrics and alert ownership.
20. Run `python scripts/verify_hosted.py --approved-origin "$PUBLIC_ORIGIN" --commit "$RELEASE_SHA"` with assertions enabled. Repeat the private synthetic journey separately.
21. Rehearse rollback to the previous compatible UI and service digests. Freeze writes first. If incompatible restore to a separate DB, verify counts, tenant boundaries and revocation, then switch routing with approval. See [recovery](02_PERFORMANCE_BACKUP_AND_DISASTER_RECOVERY.md).
22. Obtain explicit release sign-off after reviewing residual advisories, test evidence, recovery and support coverage.
23. Enable only signed-off capabilities. Keep external delivery, live scheduling, Model A and unvalidated science disabled.
