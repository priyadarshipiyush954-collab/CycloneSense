#!/usr/bin/env bash
# Run only in an empty disposable hosted Actions VM. No remote DB inputs.
set -euo pipefail
[[ "$GITHUB_ACTIONS" == true && "$COMPAT_RUNNER" == github-hosted ]]
umask 077
tmp=$(mktemp -d "$RUNNER_TEMP/private.XXXXXX")
export COMPAT_PG=compat-pg-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT
api=compat-api-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT
proxy=compat-tls-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT
trap 'docker rm -fv "$api" "$proxy" "$COMPAT_PG" >/dev/null 2>&1 || true' EXIT
export RELEASE_SHA="$(git rev-parse HEAD)"
export BUILD_TIME="$(date -u +%FT%TZ)"
export APP_VERSION="$(node -p 'require("./package.json").version')"
export OIDC_ISSUER=https://fixture.invalid OIDC_AUDIENCE=enterprise-ci TEST_KEY="$tmp/test.pem"
export OIDC_PUBLIC_KEY="$(python tests/enterprise/setup.py)"
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
migrate=$(openssl rand -hex 24)
runtime=$(openssl rand -hex 24)
export PGSSLROOTCERT="$tmp/ca.pem" BAD_CA="$tmp/wrong.pem"
for name in ca wrong; do
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=$name.invalid" \
    -keyout "$tmp/$name.key" -out "$tmp/$name.pem" 2>/dev/null
done
openssl req -new -newkey rsa:2048 -nodes -subj /CN=fixture.invalid -keyout "$tmp/server.key" -out "$tmp/csr" 2>/dev/null
echo 'subjectAltName=IP:127.0.0.1' > "$tmp/ext"
openssl x509 -req -days 1 -in "$tmp/csr" -CA "$PGSSLROOTCERT" -CAkey "$tmp/ca.key" \
  -CAcreateserial -extfile "$tmp/ext" -out "$tmp/server.pem"
chmod 644 "$PGSSLROOTCERT"
docker build -t compat-pg:local -f tests/compat/Dockerfile.postgis tests/compat
docker build -t compat-api:local -f Dockerfile.enterprise --build-arg RELEASE_SHA --build-arg BUILD_TIME --build-arg APP_VERSION .
docker run -d --name "$COMPAT_PG" -p 127.0.0.1:15432:5432 -e POSTGRES_PASSWORD compat-pg:local
for i in {1..45}; do docker exec "$COMPAT_PG" pg_isready -h 127.0.0.1 -U postgres && break; sleep 1; done
pg() { docker exec -i "$COMPAT_PG" psql -X -v ON_ERROR_STOP=1 -U postgres "$@"; }
docker cp "$tmp/server.key" "$COMPAT_PG:/tmp/server.key"
docker cp "$tmp/server.pem" "$COMPAT_PG:/tmp/server.pem"
docker exec "$COMPAT_PG" chown postgres:postgres /tmp/server.key /tmp/server.pem
pg <<SQL
ALTER SYSTEM SET ssl_cert_file='/tmp/server.pem';
ALTER SYSTEM SET ssl_key_file='/tmp/server.key';
ALTER SYSTEM SET ssl=on;
SELECT pg_reload_conf();
CREATE ROLE migrator LOGIN NOSUPERUSER NOBYPASSRLS CREATEROLE PASSWORD '$migrate';
CREATE DATABASE cyclone OWNER migrator;
SQL
pg -d cyclone -c 'CREATE EXTENSION postgis'
export MIGRATION_URL="postgresql+psycopg://migrator:$migrate@127.0.0.1:15432/cyclone?sslmode=verify-full"
export DATABASE_URL="postgresql+psycopg://cyclone_api:$runtime@127.0.0.1:15432/cyclone?sslmode=verify-full"
python -m alembic upgrade 004
pg -d cyclone -c "WITH o AS (INSERT INTO organizations(name) VALUES('Upgrade fixture') RETURNING id) INSERT INTO assets(org_id,name,kind,lat,lon) SELECT id,'Legacy site','Port',14,81 FROM o"
python -m alembic upgrade head
python -m alembic current | grep 006
docker exec -i "$COMPAT_PG" psql -X -v ON_ERROR_STOP=1 -U migrator -d cyclone < scripts/private_roles.sql
pg -d cyclone -c "ALTER ROLE cyclone_api PASSWORD '$runtime'; ALTER ROLE migrator NOCREATEROLE NOLOGIN"
pg -d cyclone < tests/compat/seed.sql
# Start the actual private release service on loopback with disposable credentials.
# No public ports, cloud endpoints or hosted identity requests.
(
  export CANDIDATE_IMAGE=compat-api:local RDS_CA_FILE="$PGSSLROOTCERT"
  export DEMO_ORIGIN_KEY="$(openssl rand -hex 32)" PUBLIC_ORIGIN=https://demo.invalid
  export OIDC_ISSUER=https://cognito-idp.ap-south-1.amazonaws.com/ap-south-1_Test
  export COGNITO_DOMAIN=https://fixture.auth.ap-south-1.amazoncognito.com
  export OIDC_CLIENT_ID=browser OIDC_CLIENT_SECRET="$(openssl rand -hex 24)"
  export OIDC_AUDIENCE=https://demo.invalid/api OIDC_REDIRECT_URI=https://demo.invalid/api/v1/auth/callback
  cat > "$tmp/loopback.yml" <<'YAML'
services:
  enterprise:
    network_mode: host
    command: ["uvicorn","app.enterprise.api:app","--host","127.0.0.1","--port","8100","--no-access-log","--no-proxy-headers"]
    healthcheck:
      interval: 3s
      start_period: 10s
YAML
  release() { docker compose -p "$api-startup" -f compose.private.yml -f "$tmp/loopback.yml" "$@"; }
  trap 'release down -v' EXIT
  release up --no-build --pull never --wait --wait-timeout 45
  release exec -T enterprise python - <<'PY'
import http.client, json, os
def probe(path, status, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", 8100, timeout=5)
    c.request("GET", "/api/v1/" + path, headers=headers or {})
    response = c.getresponse()
    assert response.status == status, (path, response.status)
    return json.load(response)
assert probe("health", 200)["alive"]
probe("ready", 403)
probe("release", 403, {"X-Demo-Origin": "wrong"})
auth = {"X-Demo-Origin": os.environ["DEMO_ORIGIN_KEY"]}
assert probe("ready", 200, auth)["database"]
assert probe("release", 200, auth)["profile"] == "production"
print("Private Compose authenticated database readiness passed")
PY
)
docker run -d --name "$api" --network host --memory 384m --memory-swap 384m --cpus 0.75 \
  -v "$PGSSLROOTCERT:/ca.pem:ro" -e PGSSLROOTCERT=/ca.pem -e DATABASE_URL -e OIDC_PUBLIC_KEY \
  -e OIDC_ISSUER -e OIDC_AUDIENCE compat-api:local uvicorn app.enterprise.api:app --host 127.0.0.1 \
  --port 8100 --no-access-log --no-proxy-headers
for i in {1..30}; do curl -fsS http://127.0.0.1:8100/api/v1/ready && break; sleep 1; done
curl -fsS http://127.0.0.1:8100/api/v1/ready
cat > "$tmp/nginx.conf" <<'CONF'
worker_processes 1;
events { worker_connections 128; }
http {
  access_log off;
  server {
    listen 127.0.0.1:18443 ssl;
    ssl_certificate /server.pem;
    ssl_certificate_key /server.key;
    location /api/v1/ { proxy_pass http://127.0.0.1:8100; }
  }
}
CONF
docker run -d --name "$proxy" --network host --memory 64m --memory-swap 64m --cpus 0.20 \
  -v "$tmp/nginx.conf:/etc/nginx/nginx.conf:ro" -v "$tmp/server.pem:/server.pem:ro" \
  -v "$tmp/server.key:/server.key:ro" nginx:stable-alpine
# The existing fixture suite needs a privileged seeder for cross-tenant setup only.
# No migration or API traffic uses this principal.
export MIGRATION_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@127.0.0.1:15432/cyclone?sslmode=verify-full"
export PYTHONPATH="$PWD/tests/enterprise"
python -m pytest -qs tests/enterprise/check_assets.py tests/enterprise/check_saas.py::test_upgrade_and_identity \
  tests/enterprise/check_saas.py::test_administration tests/enterprise/check_saas.py::test_machine \
  tests/enterprise/check_spatial.py::test_wgs84 tests/enterprise/check_spatial.py::test_validation \
  tests/enterprise/check_runtime.py::test_release tests/compat/check_database.py
for service in "$api" "$proxy"; do
  peak=$(docker exec "$service" cat /sys/fs/cgroup/memory.peak)
  echo "$service peak bytes $peak"
  docker exec "$service" grep -qx 'oom_kill 0' /sys/fs/cgroup/memory.events
  if [[ "$service" == "$api" ]]; then ((peak < 320*1024*1024)); else ((peak < 56*1024*1024)); fi
done
