#!/usr/bin/env bash
# CanBrief first-time setup. Idempotent: safe to re-run.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"

bold() { printf "\033[1m%s\033[0m\n" "$1"; }
ok()   { printf "  \033[32m\xE2\x9C\x93\033[0m %s\n" "$1"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$1"; }

bold "1/6  Checking required tools"
for tool in python3 docker; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "  ERROR: $tool is required but not on PATH"; exit 1
  fi
  ok "$tool found"
done
PY_MAJOR=$(python3 -c 'import sys;print(sys.version_info[0])')
PY_MINOR=$(python3 -c 'import sys;print(sys.version_info[1])')
if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 11 ]; }; then
  echo "  ERROR: Python 3.11+ required (found $PY_MAJOR.$PY_MINOR)"; exit 1
fi
ok "python $PY_MAJOR.$PY_MINOR"

bold "2/6  Creating .env (if missing)"
if [ ! -f .env ]; then
  cp .env.example .env
  ok ".env created from .env.example — edit and add ANTHROPIC_API_KEY"
else
  ok ".env already exists"
fi

bold "3/6  Creating Python virtualenv"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  ok "venv created at .venv"
else
  ok "venv already exists"
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip wheel >/dev/null
ok "pip upgraded"

bold "4/6  Installing workspace dependencies"
pip install -e ./backend -e ./agents \
  -e ./mcp-servers/news-rss \
  -e ./mcp-servers/ircc \
  -e ./mcp-servers/extractor \
  -q
ok "backend + agents + 3 MCP servers installed"
pip install -r requirements-dev.txt -q
ok "dev tooling installed (ruff, pytest, mypy)"

bold "5/6  Starting Postgres + Redis (docker)"
docker compose up -d postgres redis >/dev/null
ok "postgres + redis up"

bold "6/6  Applying schema"
# Wait for postgres
for i in $(seq 1 30); do
  if docker compose exec -T postgres pg_isready -U canbrief >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
docker compose exec -T postgres psql -U canbrief -d canbrief -f - < infra/init.sql >/dev/null
ok "schema applied"
if [ -f infra/seed.sql ]; then
  docker compose exec -T postgres psql -U canbrief -d canbrief -f - < infra/seed.sql >/dev/null
  ok "sources seeded"
fi

echo ""
bold "Done. Next steps:"
echo "  1. Edit .env and set ANTHROPIC_API_KEY"
echo "  2. Run: make dev          # starts services"
echo "  3. Run: make api          # in another terminal"
echo "  4. Run: make agents       # in another terminal"
echo "  5. Open: http://localhost:8000/docs"
