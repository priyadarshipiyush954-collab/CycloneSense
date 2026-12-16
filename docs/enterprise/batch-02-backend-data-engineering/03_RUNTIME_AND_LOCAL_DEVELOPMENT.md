# Isolated local runtime

Use a fresh dedicated PostgreSQL cluster. The local bootstrap creates cluster roles and sets passwords. Never point it at production. The example below uses Bash, Docker Compose v2 and OpenSSL. Keep the environment in the same shell and retain local passwords privately for subsequent starts.

```bash
export COMPOSE_FILE=docker-compose.yml:compose.enterprise.yml
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export API_PASSWORD="$(openssl rand -hex 24)"
export IMPORT_PASSWORD="$(openssl rand -hex 24)"
docker compose up -d --wait postgres
docker compose run --rm migrate
docker compose up -d --wait web enterprise
curl -fsS http://127.0.0.1:8100/api/v1/ready
```

The web client at http://127.0.0.1:3000/?view=assets#organization uses loopback port 8100 locally. Other hosts require same-origin /api/v1 proxying. Configure trusted OIDC_ISSUER, OIDC_AUDIENCE and OIDC_PUBLIC_KEY (PEM with escaped newlines) before creating the enterprise container. Provision approved synthetic users with matching issuer/subject, organizations and memberships through the database owner. Use a short-lived audience-specific access token. No token persists through reload. Without configuration private requests return 503. Compose allows only the stated loopback web origin. Outside Compose use explicit ALLOWED_ORIGINS, DATABASE_URL for cyclone_api, MIGRATION_URL only for Alembic and INGESTION_URL only for imports.

The overlay makes research optional via --profile research. Python 3.12 Linux x86-64 enterprise and enterprise-test profiles have separate hash locks. Regeneration commands are in their headers. Dockerfile.enterprise installs only runtime wheels and runs as UID 10001. The existing ML, lightweight NumPy and web locks are unchanged. Local PostGIS uses the 16-3.5 image tag, so image digest pinning remains open.

Stop with docker compose down without removing volumes. Rollback is forward-only. Before applying migrations, take a database and snapshot backup and verify restoration on an isolated cluster. Stop writes, return the UI to the earlier release with exclusions retained, isolate the new API, then restore a matched backup into a fresh cluster or apply a reviewed repair migration. Restart only after health, RLS, asset and snapshot checks. No downgrade or deployed rollback was performed.
