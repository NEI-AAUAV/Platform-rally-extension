#!/usr/bin/env bash
# Fast checks, no Docker: format, lint, types, layers, API contract and unit tests.
# Tests that need Postgres are skipped here; scripts/verify.sh runs them.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/lib.sh

export TEAM_JWT_SECRET_KEY="${TEAM_JWT_SECRET_KEY:-test_secret}"

# The web client is generated from openapi.json, so the contract comes first.
before="$(cksum <web-rally/openapi.json)"
step openapi api-rally poetry run python scripts/generate_openapi.py
finish_steps
if [[ "$before" != "$(cksum <web-rally/openapi.json)" ]]; then
  echo "FAIL  web-rally/openapi.json did not match the API. It was regenerated: review and commit it."
  exit 1
fi
step web-client web-rally pnpm run generate-client
finish_steps

step api-format api-rally poetry run ruff format --check app/
step api-lint api-rally poetry run ruff check app/
step api-layers api-rally poetry run lint-imports
step api-types api-rally poetry run mypy app/
# Nothing listens on port 1. This run must not touch a Postgres or Redis that
# happens to be running here: the fixtures drop and recreate the schema.
step api-unit api-rally env POSTGRES_SERVER=127.0.0.1 POSTGRES_PORT=1 \
  REDIS_HOST=127.0.0.1 REDIS_PORT=1 TMPDIR="$LOGS" \
  poetry run pytest app/tests/unit -q -n 4 -o addopts="" --strict-markers --strict-config
step web-lint web-rally pnpm run lint
step web-types web-rally pnpm run type-check
step web-format web-rally pnpm run format:check
step web-unit web-rally pnpm exec vitest run
step web-e2e-coverage web-rally pnpm run test:e2e:coverage-gate
finish_steps

echo "check passed. Postgres-backed tests were skipped: $(tail -n 1 "$LOGS/api-unit.log")"
