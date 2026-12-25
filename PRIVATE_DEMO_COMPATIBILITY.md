# CycloneSense private demo compatibility

Work started from PR #66 baseline `ce642dad12ab8b6daa6cbd87bec4ab15679c4c89` on `feat/private-demo-aws-compatibility`. Inputs included PREPARATION.md, INFRASTRUCTURE_FINAL_DECISION.md, private-demo.patch, the candidate manifest and [readiness matrix](release/readiness.json). Rebuild and re-review any future candidate from its own commit. Hosted, scientific and commercial readiness remain blocked. All nine scientific restrictions remain in force.

## Local evidence

| Check | Result on this branch |
|---|---|
| Python 3.12, pytest tests/compat/test_identity.py | 8 passed, 2 warnings. Includes simulated identity, hostile discovery, token and origin checks |
| node --test tests/private_gateway.test.mjs | 3 passed, 0 skipped |
| npm run lint, npm run typecheck, npm run test:web | Lint and types passed, 86 web tests passed |
| node tests/private_frontend.mjs | Private production build and Edge smoke passed locally. Checked bundle isolation and navigation including sign-in, monitoring, forecast, reports and status without external weather traffic |
| Workflow YAML and Bash syntax | Parsed locally before the remote run |
| Database and container checks | Docker and PostgreSQL unavailable locally. See the separate CI results below. |

## Isolated CI results

[Draft PR #67](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/67) at `227bc41308b7375eddd3118dd5f660801af9b0a9` passed [run 51742632859](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51742632859) on 2026-12-25 UTC. The [first run](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51742022275) stopped during seeding because feed_health.policy was missing. The correction supplies the existing `fixture` policy without changing the constraint.

| Check | Observed result |
|---|---|
| Node gateway | 3 passed, 0 skipped |
| Private frontend | Production build and browser isolation passed |
| Cognito-compatible fixtures | 8 passed, 2 warnings in 1.37 s |
| PostgreSQL 16 and PostGIS 3.4.6 | Migration through 006, restricted-role setup and synthetic seed completed |
| Integration suite | 14 passed, 2 warnings in 6.65 s. Includes certificate rejection, pooled tenant isolation across commit and rollback, spatial and dateline checks, inbox alerts, report checksums and logical restore |

The run passed 25 counted tests plus the browser check. Local web tests are separate. Database permissions, certificates and identities were simulated. Recovery used a second database in the same disposable cluster with existing roles and an ephemeral encryption key.

### Bounded load measurements

| Metric | Measured | Test condition |
|---|---:|---|
| API peak memory | 78,274,560 bytes (74.65 MiB) | Below 320 MiB |
| TLS proxy peak memory | 7,831,552 bytes (7.47 MiB) | Below 56 MiB |
| OOM kills | 0 for both containers | Zero required |
| Median and maximum request latency | 48.35 ms and 88.17 ms | 32 authenticated asset reads over loopback TLS, four clients |

These are container peaks and a short sample on a GitHub-hosted Ubuntu runner. The eight-second HTTP timeout was a test guard. No production latency target or sustained host capacity was established.

## Controls and remaining acceptance tests

* [Compatibility runner](scripts/check_private.sh) builds PostgreSQL 16 with checksum-verified PostGIS 3.4.6. A disposable administrator bootstraps PostGIS, provisions test credentials, seeds cross-tenant data and performs dump/restore. A non-superuser database owner with temporary CREATEROLE runs 001Ã¢â‚¬â€œ004, then upgrades a fixture to 006. [Post-migration grants](scripts/private_roles.sql) move five security-definer functions to a non-login role with explicit policies and a fixed search path. Disable migration login after setup. The API must have neither role management nor RLS bypass.
* [Database checks](tests/compat/check_database.py) exercise FORCE RLS, cross-tenant denial on a single reused connection after commit and rollback, dateline distance, inbox evaluation and deduplication, reports, checksums and isolation after encrypted logical restore. The load fixture uses local signed bearer tokens. Cognito fixtures run separately. Require both suites and the existing 3.5 checks before acceptance.
* This simulates restricted privileges. On RDS verify the actual engine minor, extension availability and ownership, delegated grants, restore under managed privileges, key custody, session revocation and recovery time. Use a private endpoint and `postgresql+psycopg://cyclone_api:<encoded-secret>@<actual-rds-endpoint>:5432/cyclone?sslmode=verify-full`. Mount a reviewed current regional bundle via RDS_CA_FILE read-only as PGSSLROOTCERT. Require successful verification and rejection of wrong hostname and unrelated CA before use. Rehearse certificate rotation.
* Require an administrator-created Mumbai user pool with self-signup disabled, MFA required and software-token TOTP as the sole second factor. Enroll every invited user and test enrollment, challenge, recovery and revocation. Disable alternative sign-in paths that bypass MFA. Use a confidential authorization-code client with openid, S256 PKCE and short token lifetimes (at most 15 minutes). Pin OIDC_ISSUER to the exact pool URL under https://cognito-idp.ap-south-1.amazonaws.com and COGNITO_DOMAIN to the exact HTTPS login origin under auth.ap-south-1.amazoncognito.com. Register only PUBLIC_ORIGIN plus `/api/v1/auth/callback` and sign-out `/?view=welcome`. Validate [resource binding](https://docs.aws.amazon.com/cognito/latest/developerguide/authorization-endpoint.html) to the HTTPS OIDC_AUDIENCE, separate from OIDC_CLIENT_ID. Verify both token types, nonce, state replay denial, JWKS rollover, secure cookie expiry, CSRF and local session invalidation followed by [provider logout](https://docs.aws.amazon.com/cognito/latest/developerguide/logout-endpoint.html). No pool exists from this work.
* Build a separate unlinked candidate with `node scripts/private_build.mjs ../new-private-output` into a fresh path. Keep the public build unchanged. Supply ENTERPRISE_ORIGIN as a fixed HTTPS backend, PUBLIC_ORIGIN, OIDC_CLIENT_ID and COGNITO_DOMAIN to the server gateway. Share a randomly generated 64-hex DEMO_ORIGIN_KEY only between gateway and API. Keep OIDC_CLIENT_SECRET API-only. Never use browser-prefixed secrets. Verify actual Vercel request path preservation, separate Set-Cookie headers, approved redirects, no shared caching, protected access and log redaction. Confirm direct API denial except minimal health, TLS proxy header handling and key rotation. Require a dedicated empty database populated only with reviewed synthetic fixtures. No ingestion scheduler, worker, research service, external delivery or real customer data. Evaluate manually into the inbox only.

## Resource decision

The 1 GB host remains unproven. A single API process capped at 384 MiB and 0.75 CPU plus a 64 MiB, 0.20 CPU TLS proxy leaves nominally 576 MiB of 1 GiB for OS, Docker and overhead. Keep PostgreSQL separate. CI requires zero OOM kills and peaks below 320 and 56 MiB respectively. It measures median and maximum latency over 32 TLS asset reads with four clients and an eight-second HTTP timeout. Require a later representative soak including login, report generation, restart, OS memory pressure, CPU credits and network latency before accepting this size.

Carry forward the decision record's $58.95 inclusive planning estimate against $60, leaving $1.05. This assumes the documented tax, conversion, contingency, small user count and usage allowances. Avoid idle workers, duplicate storage, extra address allocations and unbounded logs or transfers. Retain private networking, encrypted backups, monitoring and access protection. Recheck actual plan eligibility, backup retention, transfer and taxes before any spending. Block if the inclusive ceiling cannot be met.

## Hosted startup and merge review

The [standard release](compose.release.yml) retains the existing generic OIDC configuration and database readiness check. The [private release](compose.private.yml) is a **standalone** alternative. Do not combine these files. The private service runs the prebuilt API only, with no worker or research URL. Supply a reviewed digest via CANDIDATE_IMAGE, a readable PEM bundle via RDS_CA_FILE, a random 64-character lowercase hexadecimal DEMO_ORIGIN_KEY and the private identity and database settings above. Keep the key server-side. The public origin must be a bare HTTPS origin without a path or trailing slash.

The private health check sends the key from the container environment to loopback only and requires HTTP 200 from /api/v1/ready (database schema 006). /api/v1/health only reports process liveness. Generic deployments retain the existing authentication contract. If a gateway key is configured, origin checks apply. Cognito and explicitly private configurations require the gateway key and cannot fall back to generic startup when private settings are incomplete.

The [compatibility runner](scripts/check_private.sh) starts private Compose with a disposable database, fixture endpoints and a loopback-only listener. It checks the production profile, denial of unauthenticated readiness and wrong-key release requests, and authenticated readiness and release metadata. This startup check runs separately from the bounded bearer-token load test.

At commit `1c55e14`, [ordinary CI](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51743671805) passed including PostGIS 3.5 and browser persistence. [Compatibility CI](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/51743671860) also passed. The real-model checkpoint test was deselected. Require both workflows on the current head and a clean merge simulation before recommending merge. Check deployment exclusions separately before any update to main. Hosted verification, scientific approval and commercial release remain blocked.
