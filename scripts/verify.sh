#!/usr/bin/env bash
# Most of what CI blocks a change for: check.sh, the whole API suite on a
# throwaway Postgres, and the mocked browser suite. The end of the output lists
# what only CI covers.
set -euo pipefail
cd "$(dirname "$0")/.."

scripts/check.sh
source scripts/lib.sh

# A random port and an in-memory disk, so worktrees can verify side by side and
# never touch a development database.
container="rally-verify-$$"
trap 'docker stop "$container" >/dev/null 2>&1 || true' EXIT
docker run -d --rm --name "$container" --tmpfs /var/lib/postgresql/data \
  -p 127.0.0.1::5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=rally \
  postgres:15 -c fsync=off -c synchronous_commit=off -c full_page_writes=off \
  -c max_connections=300 >/dev/null
for attempt in $(seq 1 60); do
  docker exec "$container" pg_isready -q -h 127.0.0.1 -U postgres 2>/dev/null && break
  [[ "$attempt" -lt 60 ]] || { echo "FAIL  Postgres did not start in 60 s"; exit 1; }
  sleep 1
done
docker exec "$container" psql -qU postgres -c 'CREATE DATABASE rally_test'
port="$(docker port "$container" 5432 | head -n 1 | sed 's/.*://')"

export TEAM_JWT_SECRET_KEY="${TEAM_JWT_SECRET_KEY:-test_secret}"
step api-all api-rally env POSTGRES_SERVER=127.0.0.1 POSTGRES_PORT="$port" \
  POSTGRES_USER=postgres POSTGRES_PASSWORD=postgres POSTGRES_DB=rally \
  REDIS_HOST=127.0.0.1 REDIS_PORT=1 TMPDIR="$LOGS" \
  poetry run pytest app/tests/ -q -n "${VERIFY_WORKERS:-10}" --require-pg \
  -o addopts="" --strict-markers --strict-config -o faulthandler_timeout=120
# CI=true refuses to reuse a preview server that is already running, which could
# be serving another worktree's build.
# Screenshots are compared on Linux only: that is what CI renders, and fonts
# differ between systems.
skip_visual=""
[[ "$(uname)" == Linux ]] || skip_visual="--grep-invert='visual regression'"
step web-e2e web-rally env CI=true bash -c \
  "pnpm run build && pnpm run test:e2e --project=chromium --project=mobile \
   --reporter=line --workers=${E2E_WORKERS:-6} $skip_visual"
finish_steps

echo "verify passed: $(tail -n 1 "$LOGS/api-all.log")"
[[ -z "$skip_visual" ]] || echo "Not run: screenshot comparison (Linux only; CI runs it)."
echo "Not run: coverage floors (CI enforces them; see .github/workflows/tests.yml)."
echo "Not run: fullstack browser suite (see web-rally/tests/e2e-fullstack/README.md)."
