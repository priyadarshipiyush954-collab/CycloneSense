#!/bin/bash
# CI only. The dedicated ephemeral Compose project must never target another database.
set -euo pipefail
test "$GITHUB_ACTIONS" = true
umask 077
export COMPOSE_PROJECT_NAME="cyclone_ci_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}"
export COMPOSE_FILE=docker-compose.yml:compose.enterprise.yml
export TEST_KEY="$RUNNER_TEMP/enterprise-test.pem"
export OIDC_ISSUER=https://fixture.invalid OIDC_AUDIENCE=enterprise-ci
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export API_PASSWORD="$(openssl rand -hex 24)"
export IMPORT_PASSWORD="$(openssl rand -hex 24)"
export MIGRATION_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@127.0.0.1:15432/cyclone"
export DATABASE_URL="postgresql+psycopg://cyclone_api:$API_PASSWORD@127.0.0.1:15432/cyclone"
export INGESTION_URL="postgresql+psycopg://cyclone_import:$IMPORT_PASSWORD@127.0.0.1:15432/cyclone"
export SNAPSHOT_DIR="$RUNNER_TEMP/snapshots"
export CHROMIUM_BIN="$(command -v google-chrome)"
export OIDC_PUBLIC_KEY="$(python tests/enterprise/setup.py)"
test -n "$OIDC_PUBLIC_KEY"
trap 'docker compose down --volumes; rm -f "$TEST_KEY" "$TEST_KEY.token"' EXIT
docker compose up -d --wait postgres
docker compose build migrate enterprise web
docker compose run --rm migrate
docker compose run --rm migrate
docker compose up -d --wait web enterprise
docker compose exec -T enterprise python -c 'import os; assert os.getuid()!=0'
python -m pytest -q tests/enterprise/check_*.py --tb=short
docker compose run --rm importer run --source ibtracs
docker compose run --rm importer run --source gdacs-demo --input gdacs.json
docker compose run --rm importer status
node tests/enterprise/browser.mjs create
docker compose restart enterprise
docker compose up -d --wait enterprise
node tests/enterprise/browser.mjs restart
docker compose stop postgres
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8100/api/v1/ready)" = 503
curl -fsS http://127.0.0.1:8100/api/v1/health
docker compose up -d --wait postgres enterprise
curl -fsS http://127.0.0.1:8100/api/v1/ready
docker compose run --rm --no-deps -e OIDC_ISSUER= enterprise python -c '
from fastapi.testclient import TestClient
from app.enterprise.api import app
assert TestClient(app).get("/api/v1/assets").status_code==503'
