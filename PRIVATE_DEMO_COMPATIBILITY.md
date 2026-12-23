# CycloneSense private demo compatibility

Local review of PR #66 baseline `ce642dad12ab8b6daa6cbd87bec4ab15679c4c89` on `feat/private-demo-aws-compatibility`. Inputs included PREPARATION.md, INFRASTRUCTURE_FINAL_DECISION.md, private-demo.patch, the candidate manifest and [readiness matrix](release/readiness.json). Rebuild and re-review any future candidate from its own commit. Hosted, scientific and commercial readiness remain blocked. All nine scientific restrictions remain in force.

## Evidence

| Check | Result on this branch |
|---|---|
| Python 3.12, pytest tests/compat/test_identity.py | 8 passed, 2 warnings. Includes simulated identity, hostile discovery, token and origin checks |
| node --test tests/private_gateway.test.mjs | 3 passed, 0 skipped |
| npm run lint, npm run typecheck, npm run test:web | Lint and types passed, 86 web tests passed |
| node tests/private_frontend.mjs | Private production build and Edge smoke passed locally. Checked bundle isolation and navigation including sign-in, monitoring, forecast, reports and status without external weather traffic |
| Workflow YAML and Bash syntax | Parsed locally. No Actions execution |
| PostgreSQL, real certificate rejection, synthetic API pilot, restore, cgroup and latency tests | Unrun. Docker and local PostgreSQL unavailable. Existing PostGIS 3.5 regression remains separate and was not rerun here |

## Controls and remaining acceptance tests

* [Compatibility runner](scripts/check_private.sh) builds PostgreSQL 16 with checksum-verified PostGIS 3.4.6. A disposable administrator bootstraps PostGIS, provisions test credentials, seeds cross-tenant data and performs dump/restore. A non-superuser database owner with temporary CREATEROLE runs 001–004, then upgrades a fixture to 006. [Post-migration grants](scripts/private_roles.sql) move five security-definer functions to a non-login role with explicit policies and a fixed search path. Disable migration login after setup. The API must have neither role management nor RLS bypass.
* [Database checks](tests/compat/check_database.py) exercise FORCE RLS, cross-tenant denial on a single reused connection after commit and rollback, dateline distance, inbox evaluation and deduplication, reports, checksums and isolation after encrypted logical restore. The load fixture uses local signed bearer tokens. Cognito fixtures run separately. Require both suites and the existing 3.5 checks before acceptance.
* This simulates restricted privileges. On RDS verify the actual engine minor, extension availability and ownership, delegated grants, restore under managed privileges, key custody, session revocation and recovery time. Use a private endpoint and `postgresql+psycopg://cyclone_api:<encoded-secret>@<actual-rds-endpoint>:5432/cyclone?sslmode=verify-full`. Mount a reviewed current regional bundle via RDS_CA_FILE read-only as PGSSLROOTCERT. Require successful verification and rejection of wrong hostname and unrelated CA before use. Rehearse certificate rotation.
* Require an administrator-created Mumbai user pool with self-signup disabled, MFA required and software-token TOTP as the sole second factor. Enroll every invited user and test enrollment, challenge, recovery and revocation. Disable alternative sign-in paths that bypass MFA. Use a confidential authorization-code client with openid, S256 PKCE and short token lifetimes (at most 15 minutes). Pin OIDC_ISSUER to the exact pool URL under https://cognito-idp.ap-south-1.amazonaws.com and COGNITO_DOMAIN to the exact HTTPS login origin under auth.ap-south-1.amazoncognito.com. Register only PUBLIC_ORIGIN plus `/api/v1/auth/callback` and sign-out `/?view=welcome`. Validate [resource binding](https://docs.aws.amazon.com/cognito/latest/developerguide/authorization-endpoint.html) to the HTTPS OIDC_AUDIENCE, separate from OIDC_CLIENT_ID. Verify both token types, nonce, state replay denial, JWKS rollover, secure cookie expiry, CSRF and local session invalidation followed by [provider logout](https://docs.aws.amazon.com/cognito/latest/developerguide/logout-endpoint.html). No pool exists from this work.
* Build a separate unlinked candidate with `node scripts/private_build.mjs ../new-private-output` into a fresh path. Keep the public build unchanged. Supply ENTERPRISE_ORIGIN as a fixed HTTPS backend, PUBLIC_ORIGIN, OIDC_CLIENT_ID and COGNITO_DOMAIN to the server gateway. Share a randomly generated 64-hex DEMO_ORIGIN_KEY only between gateway and API. Keep OIDC_CLIENT_SECRET API-only. Never use browser-prefixed secrets. Verify actual Vercel request path preservation, separate Set-Cookie headers, approved redirects, no shared caching, protected access and log redaction. Confirm direct API denial except minimal health, TLS proxy header handling and key rotation. Require a dedicated empty database populated only with reviewed synthetic fixtures. No ingestion scheduler, worker, research service, external delivery or real customer data. Evaluate manually into the inbox only.

## Resource decision

The 1 GB host remains unproven. A single API process capped at 384 MiB and 0.75 CPU plus a 64 MiB, 0.20 CPU TLS proxy leaves nominally 576 MiB of 1 GiB for OS, Docker and overhead. Keep PostgreSQL separate. CI requires zero OOM kills and peaks below 320 and 56 MiB respectively. It measures median and maximum latency over 32 TLS asset reads with four clients and an eight-second HTTP timeout. Require a later representative soak including login, report generation, restart, OS memory pressure, CPU credits and network latency before accepting this size.

Carry forward the decision record's $58.95 inclusive planning estimate against $60, leaving $1.05. This assumes the documented tax, conversion, contingency, small user count and usage allowances. Avoid idle workers, duplicate storage, extra address allocations and unbounded logs or transfers. Retain private networking, encrypted backups, monitoring and access protection. Recheck actual plan eligibility, backup retention, transfer and taxes before any spending. Block if the inclusive ceiling cannot be met.

## Remote gate and proposed commands

**Hold push.** Repository Pages was disabled at inspection. CD publication and Render jobs are disabled. Vercel showed automatic deployments including branch previews. The branch-specific [Git exclusion](https://vercel.com/docs/project-configuration/git-configuration) in vercel.json alone cannot prove exclusion across connected projects. Require read-only evidence for every Vercel project, Render auto-deploy and previews, GitHub Apps, repository and organization hooks, Pages and other deployment integrations for both push and draft PR events. Recheck main, CI triggers and available free runner allowance. Stop on missing evidence or possible charges. No settings changed.

Only after that gate and explicit approval, from the reviewed local commit with authenticated GitHub CLI, use PowerShell. Opening the draft triggers [compatibility CI](.github/workflows/private-compatibility.yml) and existing PR checks. No workflow dispatch is needed. Wait for the run to appear before watching it.

```powershell
$branch = 'feat/private-demo-aws-compatibility'
git push -u origin feat/private-demo-aws-compatibility
gh pr create --draft --base main --head $branch --title "Private demo AWS compatibility" --body "Local fixtures and isolated compatibility CI. See PRIVATE_DEMO_COMPATIBILITY.md. Hosting and release remain blocked."
gh run list --workflow private-compatibility.yml --branch $branch --event pull_request --limit 1
$id = gh run list --workflow private-compatibility.yml --branch $branch --event pull_request --commit (git rev-parse HEAD) --limit 1 --json databaseId --jq '.[0].databaseId'
if (!$id) { throw 'No matching compatibility run yet' }
gh run watch $id --exit-status
gh pr checks $branch --watch
```

Review required jobs for skipped or missing checks. No merge, deployment or provisioning is part of this procedure.
