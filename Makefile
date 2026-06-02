.PHONY: up down migrate test lint fmt
up:
	docker compose up -d
down:
	docker compose down
migrate:
	./scripts/migrate.sh
test:
	uv run pytest -v
lint:
	uv run ruff check .
fmt:
	uv run ruff format .
