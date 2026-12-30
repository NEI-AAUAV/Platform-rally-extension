#!/usr/bin/env bash
# Says what this machine is missing to work on Rally, and how to get it.
cd "$(dirname "$0")/.." || exit 1
missing=0

need() { # need <description> <test command> <how to fix>
  local description="$1" test_command="$2" fix="$3"
  if bash -c "$test_command" >/dev/null 2>&1; then
    echo "ok       $description"
  else
    echo "MISSING  $description -> $fix"
    missing=1
  fi
}

need "Python 3.12" "command -v python3.12" "install Python 3.12"
need "Poetry" "command -v poetry" "https://python-poetry.org/docs/#installation"
need "Node 24 or newer" "node -e 'process.exit(+process.versions.node.split(\".\")[0] < 24 ? 1 : 0)'" "install Node 24"
need "pnpm" "command -v pnpm" "https://pnpm.io/installation"
need "API packages" "cd api-rally && poetry run python -c 'import fastapi, pytest'" "make setup"
need "web packages" "test -d web-rally/node_modules" "make setup"
need "Playwright browser" "cd web-rally && node -e 'process.exit(require(\"fs\").existsSync(require(\"@playwright/test\").chromium.executablePath()) ? 0 : 1)'" "make setup (needed by make verify)"
need "Docker running" "docker info" "start Docker (needed by make verify and make dev)"
need "git hook" "test \"\$(git config core.hooksPath)\" = .githooks" "make setup, or keep your own hooks and ignore this (it refuses pushes to main)"
need ".env" "test -f .env" "cp .env.example .env (needed by make dev)"
exit "$missing"
