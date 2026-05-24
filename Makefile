.PHONY: help bootstrap dev up down logs api agents mcp test fmt lint migrate seed clean

help:
	@echo "CanBrief — make targets"
	@echo ""
	@echo "  bootstrap    First-time setup: venv, deps, .env, docker volumes"
	@echo "  dev          Bring up Postgres+Redis, run API and agent graph"
	@echo "  up           Start docker services (postgres, redis)"
	@echo "  down         Stop docker services"
	@echo "  logs         Tail docker logs"
	@echo "  api          Run FastAPI service (foreground)"
	@echo "  agents       Run agent graph worker (foreground)"
	@echo "  mcp          Run all MCP servers in background"
	@echo "  migrate      Apply Postgres schema (infra/init.sql)"
	@echo "  seed         Insert sample news_sources rows"
	@echo "  test         Run pytest across backend + agents + mcp-servers"
	@echo "  fmt          ruff format"
	@echo "  lint         ruff check + mypy"
	@echo "  clean        Remove caches and venv"

bootstrap:
	@bash scripts/bootstrap.sh

up:
	docker compose up -d postgres redis
	@echo "Postgres: localhost:5432 | Redis: localhost:6379"

down:
	docker compose down

logs:
	docker compose logs -f

migrate:
	docker compose exec -T postgres psql -U canbrief -d canbrief < infra/init.sql

seed:
	docker compose exec -T postgres psql -U canbrief -d canbrief < infra/seed.sql

api:
	. .venv/bin/activate && cd backend && uvicorn canbrief.main:app --reload --host 0.0.0.0 --port 8000

agents:
	. .venv/bin/activate && cd agents && python -m canbrief_agents.graph

mcp:
	@bash scripts/run_mcp_servers.sh

dev: up migrate
	@echo "Stack is up. Open 3 terminals:"
	@echo "  1) make api"
	@echo "  2) make agents"
	@echo "  3) make mcp"

test:
	. .venv/bin/activate && pytest backend agents mcp-servers -q

fmt:
	. .venv/bin/activate && ruff format backend agents mcp-servers

lint:
	. .venv/bin/activate && ruff check backend agents mcp-servers

clean:
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
