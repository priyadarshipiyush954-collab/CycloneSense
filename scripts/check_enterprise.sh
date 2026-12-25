#!/bin/bash
# CI only. The dedicated ephemeral Compose project must never target another database.
set -euo pipefail
test "$GITHUB_ACTIONS" = true
umask 077
export RELEASE_SHA="$(git rev-parse HEAD)"
export BUILD_TIME="$(date -u +%FT%TZ)"
export APP_VERSION="$(node -p 'require("./package.json").version')"
docker compose version
RDS_CA_FILE=/tmp/fixture.pem COGNITO_DOMAIN=https://example.auth.ap-south-1.amazoncognito.com DEMO_ORIGIN_KEY=fixture CANDIDATE_IMAGE=local.invalid/candidate PUBLIC_ORIGIN=https://app.invalid DATABASE_URL=fixture OIDC_ISSUER=https://issuer.invalid OIDC_CLIENT_ID=example OIDC_CLIENT_SECRET=fixture OIDC_AUDIENCE=example-api OIDC_REDIRECT_URI=https://app.invalid/api/v1/auth/callback docker compose -f compose.release.yml config -q
export COMPOSE_PROJECT_NAME="cyclone_ci_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}"
export COMPOSE_FILE=docker-compose.yml:compose.enterprise.yml
export TEST_KEY="$RUNNER_TEMP/enterprise-test.pem"
export OIDC_ISSUER=https://fixture.invalid OIDC_AUDIENCE=enterprise-ci
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export WORKER_PASSWORD="$(openssl rand -hex 24)"
export WORKER_URL="postgresql+psycopg://cyclone_worker:$WORKER_PASSWORD@127.0.0.1:15432/cyclone"
export API_PASSWORD="$(openssl rand -hex 24)"
export IMPORT_PASSWORD="$(openssl rand -hex 24)"
export MIGRATION_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@127.0.0.1:15432/cyclone"
export DATABASE_URL="postgresql+psycopg://cyclone_api:$API_PASSWORD@127.0.0.1:15432/cyclone"
export INGESTION_URL="postgresql+psycopg://cyclone_import:$IMPORT_PASSWORD@127.0.0.1:15432/cyclone"
export SNAPSHOT_DIR="$RUNNER_TEMP/snapshots"
export CHROMIUM_BIN="$(command -v google-chrome)"
export OIDC_PUBLIC_KEY="$(python tests/enterprise/setup.py)"
test -n "$OIDC_PUBLIC_KEY"
trap 'docker compose --profile research --profile automation down --volumes; rm -f "$TEST_KEY" "$TEST_KEY.token"' EXIT
docker compose up -d --wait postgres
docker compose build migrate enterprise web
python -m alembic upgrade 004
docker compose exec -T postgres psql -U postgres -d cyclone -v ON_ERROR_STOP=1 -c "WITH o AS (INSERT INTO organizations(name) VALUES('Upgrade fixture') RETURNING id) INSERT INTO assets(org_id,name,kind,lat,lon) SELECT id,'Legacy site','Port',14,81 FROM o"
docker compose run --rm migrate
docker compose run --rm migrate
docker compose --profile research up -d --wait api
time docker compose up -d --wait web enterprise
docker image inspect --format '{{.Size}}' "$(docker compose images -q enterprise)"
export EVAL_FILE="$RUNNER_TEMP/evaluation.json"
python -m venv "$RUNNER_TEMP/light"
light="$RUNNER_TEMP/light/bin/python"
"$light" -m pip install --only-binary=:all: --require-hashes -r requirements/locks/trajectory-linux.txt
"$light" -m app.evaluation --output "$EVAL_FILE"
"$light" -m app.evaluation --output "$EVAL_FILE.repeat"
cmp "$EVAL_FILE" "$EVAL_FILE.repeat"
python -m ml.preflight --config ml/replay-plan.json --report "$EVAL_FILE" --output "$RUNNER_TEMP/plan"
python -c 'import json,os; d=json.load(open(os.environ["EVAL_FILE"])); print("matched", {k:v["overall"] for k,v in d["metrics"].items()})'
docker compose exec -T enterprise python -c 'import os; assert os.getuid()!=0'
python -m pytest -s -q tests/enterprise/check_*.py --tb=short
docker compose run --rm importer run --source ibtracs
docker compose run --rm importer run --source gdacs-demo --input gdacs.json
docker compose run --rm importer status
export SCHEDULER_ENABLED=true SCHEDULE_SECONDS=10 FIXTURE_INGESTION=true
docker compose --profile automation up -d --wait worker
docker compose exec -T worker python -c 'import os; assert os.getuid()!=0'
docker image inspect --format 'Worker bytes {{.Size}}' "$(docker compose images -q worker)"
docker compose restart worker
docker compose --profile automation up -d --wait worker
sleep 12
docker compose logs worker
docker compose exec -T postgres psql -U postgres -d cyclone -Atc "select count(*) from jobs where status='succeeded' and detail->>'fixture' is not null" | grep -E '^[1-9][0-9]*$'
docker compose stop worker
node tests/enterprise/browser.mjs create
docker compose restart enterprise
docker compose up -d --wait enterprise
node tests/enterprise/browser.mjs restart
python -m scripts.rehearse
docker compose stop postgres
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8100/api/v1/ready)" = 503
curl -fsS http://127.0.0.1:8100/api/v1/health
docker compose up -d --wait postgres enterprise
curl -fsS http://127.0.0.1:8100/api/v1/ready
docker compose run --rm --no-deps -e OIDC_ISSUER= enterprise python -c '
from fastapi.testclient import TestClient
from app.enterprise.api import app
assert TestClient(app).get("/api/v1/assets").status_code==503'
