#!/usr/bin/env bash
# Ephemeral Linux runner only. No registry output.
set -euo pipefail
RELEASE_SHA="$(git rev-parse HEAD)"
export RELEASE_SHA
for role in monitoring research-api; do
  file=Dockerfile
  port=13254:3000
  if [[ $role == research-api ]]; then file=Dockerfile.python; port=18254:8000; fi
  image="cyclonesense-$role:stage-2-5-4"
  time docker build --no-cache --build-arg RELEASE_SHA -f "$file" -t "$image" .
  docker image inspect --format '{{.Id}} {{.Size}}' "$image"
  id=$(docker run -d -p "127.0.0.1:$port" "$image")
  trap 'docker rm -f "$id"' EXIT
  test "$(docker exec "$id" id -u)" -ne 0
  if [[ $role == research-api ]]; then
    docker exec "$id" python -c 'from pathlib import Path
from ml.artifacts import PINS, load_verified
for pin in PINS: load_verified(Path("models"), pin)'
  fi
  python scripts/check_services.py "$role" --port "${port%:*}"
  docker stop -t 15 "$id"
  code=$(docker inspect -f '{{.State.ExitCode}}' "$id")
  if [[ $role == research-api ]]; then
    # Uvicorn can re-raise SIGTERM after completing shutdown.
    [[ $code == 0 || $code == 143 ]]
    docker logs "$id" 2>&1 | grep 'Application shutdown complete'
  else
    test "$code" = 0
  fi
  docker start "$id"
  python scripts/check_services.py "$role" --port "${port%:*}"
  docker stats --no-stream "$id"
  if [[ $role == research-api ]]; then CHECK_RESEARCH=1 node tests/feedBrowserSmoke.mjs; fi
  docker rm -f "$id"
  trap - EXIT
done
