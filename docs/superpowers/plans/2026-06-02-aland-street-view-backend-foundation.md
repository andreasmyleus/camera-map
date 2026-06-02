# Åland Street View: Backend Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the dockerized backend foundation for Åland Street View: a PostGIS schema delivered as idempotent SQL migrations, a minimal FastAPI app, and a tested spatial repository layer that can insert images and query them by bounding box.

**Architecture:** A docker-compose dev stack runs Postgres+PostGIS and Redis. The FastAPI app exposes a health endpoint and a thin repository layer that talks to PostGIS directly with SQLAlchemy + GeoAlchemy2 (raw SQL is justified here because PostGIS geometry and later `ST_AsMVT` cannot go through the Supabase REST client cleanly). Schema lives in plain, idempotent SQL migrations under `supabase/migrations/`, so the same files apply to local Postgres and to Supabase in production.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.x, GeoAlchemy2, psycopg (v3), pytest, Postgres 16 + PostGIS 3, Redis 7, Docker Compose, uv for dependency management, ruff for lint/format.

---

## File Structure

- `pyproject.toml` — backend package metadata, dependencies (uv), ruff config.
- `docker-compose.yml` — dev services: `db` (postgis/postgis), `redis`.
- `.env.example` — connection settings template.
- `backend/app/__init__.py` — package marker.
- `backend/app/config.py` — settings loaded from environment (Pydantic Settings).
- `backend/app/db.py` — SQLAlchemy engine/session factory.
- `backend/app/main.py` — FastAPI app + `/health`.
- `backend/app/repositories/images.py` — spatial repository: `insert_image`, `images_in_bbox`.
- `supabase/migrations/0001_enable_postgis.sql` — enable PostGIS extension.
- `supabase/migrations/0002_core_schema.sql` — `captures`, `sequences`, `images`, `image_edges`, `processing_jobs` + indexes.
- `backend/tests/conftest.py` — pytest fixtures: test DB engine, applies migrations, per-test transaction rollback.
- `backend/tests/test_health.py` — health endpoint test.
- `backend/tests/test_images_repository.py` — spatial insert + bbox query tests.
- `Makefile` — `make up`, `make migrate`, `make test`, `make lint`.

Each file has one responsibility: `config.py` only reads settings, `db.py` only wires the engine, repositories only contain data access, migrations only contain schema.

---

## Task 1: Project scaffold and dependencies

**Files:**
- Create: `pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `.env.example`
- Create: `Makefile`

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "aland-street-view"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "sqlalchemy>=2.0",
    "geoalchemy2>=0.15",
    "psycopg[binary]>=3.2",
    "pydantic-settings>=2.5",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "httpx>=0.27",
    "ruff>=0.7",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.pytest.ini_options]
testpaths = ["backend/tests"]
```

- [ ] **Step 2: Create the package marker and env template**

`backend/app/__init__.py`:

```python
```

`.env.example`:

```bash
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/aland
TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/aland_test
REDIS_URL=redis://localhost:6379/0
```

- [ ] **Step 3: Create the `Makefile`**

```makefile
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
```

- [ ] **Step 4: Install and verify the toolchain**

Run: `uv sync && uv run ruff --version`
Expected: ruff prints a version, no dependency resolution errors.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml backend/app/__init__.py .env.example Makefile
git commit -m "chore: project scaffold and dependencies"
```

---

## Task 2: Docker Compose dev stack

**Files:**
- Create: `docker-compose.yml`

- [ ] **Step 1: Create `docker-compose.yml`**

```yaml
services:
  db:
    image: postgis/postgis:16-3.4
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: aland
    ports:
      - "5432:5432"
    volumes:
      - dbdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 10

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  dbdata:
```

- [ ] **Step 2: Start the stack and verify health**

Run: `docker compose up -d && docker compose ps`
Expected: `db` shows `(healthy)`, `redis` shows `running`.

- [ ] **Step 3: Create the test database**

Run: `docker compose exec db psql -U postgres -c "CREATE DATABASE aland_test;"`
Expected: `CREATE DATABASE`. (If it already exists, that is fine; re-running is harmless for dev.)

- [ ] **Step 4: Commit**

```bash
git add docker-compose.yml
git commit -m "chore: docker compose dev stack with postgis and redis"
```

---

## Task 3: Idempotent SQL migrations

**Files:**
- Create: `supabase/migrations/0001_enable_postgis.sql`
- Create: `supabase/migrations/0002_core_schema.sql`
- Create: `scripts/migrate.sh`

- [ ] **Step 1: Create the PostGIS migration**

`supabase/migrations/0001_enable_postgis.sql`:

```sql
create extension if not exists postgis;
```

- [ ] **Step 2: Create the core schema migration**

`supabase/migrations/0002_core_schema.sql`:

```sql
create table if not exists captures (
    id uuid primary key default gen_random_uuid(),
    captured_at timestamptz,
    camera text,
    raw_object_path text,
    status text not null default 'uploaded'
        check (status in ('uploaded', 'processing', 'done', 'failed')),
    created_at timestamptz not null default now()
);

create table if not exists sequences (
    id uuid primary key default gen_random_uuid(),
    capture_id uuid not null references captures(id) on delete cascade,
    name text,
    road_ref text,
    created_at timestamptz not null default now()
);

create table if not exists images (
    id uuid primary key default gen_random_uuid(),
    sequence_id uuid not null references sequences(id) on delete cascade,
    seq_index integer not null,
    geom geography(Point, 4326) not null,
    captured_at timestamptz,
    heading double precision,
    altitude double precision,
    original_path text,
    masked_path text,
    tiles_prefix text,
    width integer,
    height integer,
    is_masked boolean not null default false
);

create table if not exists image_edges (
    from_image_id uuid not null references images(id) on delete cascade,
    to_image_id uuid not null references images(id) on delete cascade,
    kind text not null check (kind in ('sequence', 'spatial')),
    distance_m double precision,
    bearing double precision,
    primary key (from_image_id, to_image_id, kind)
);

create table if not exists processing_jobs (
    id uuid primary key default gen_random_uuid(),
    capture_id uuid not null references captures(id) on delete cascade,
    kind text not null,
    status text not null default 'pending',
    error text,
    created_at timestamptz not null default now()
);

create index if not exists images_geom_gix on images using gist (geom);
create index if not exists images_sequence_idx on images (sequence_id, seq_index);
```

- [ ] **Step 3: Create the migration runner**

`scripts/migrate.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
DB_URL="${1:-${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/aland}}"
for f in supabase/migrations/*.sql; do
  echo "Applying $f"
  psql "$DB_URL" -v ON_ERROR_STOP=1 -f "$f"
done
```

Make it executable: `chmod +x scripts/migrate.sh`

- [ ] **Step 4: Apply migrations to both databases and verify**

Run:
```bash
psql "postgresql://postgres:postgres@localhost:5432/aland" -f supabase/migrations/0001_enable_postgis.sql
psql "postgresql://postgres:postgres@localhost:5432/aland" -f supabase/migrations/0002_core_schema.sql
psql "postgresql://postgres:postgres@localhost:5432/aland" -c "\dt"
```
Expected: lists `captures`, `sequences`, `images`, `image_edges`, `processing_jobs`.

- [ ] **Step 5: Verify idempotency by re-running**

Run: `psql "postgresql://postgres:postgres@localhost:5432/aland" -f supabase/migrations/0002_core_schema.sql`
Expected: no errors (all `if not exists` guards hold).

- [ ] **Step 6: Commit**

```bash
git add supabase/migrations scripts/migrate.sh
git commit -m "feat: idempotent postgis schema migrations"
```

---

## Task 4: Settings and database wiring

**Files:**
- Create: `backend/app/config.py`
- Create: `backend/app/db.py`

- [ ] **Step 1: Create `config.py`**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/aland"
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/aland_test"
    redis_url: str = "redis://localhost:6379/0"


settings = Settings()
```

- [ ] **Step 2: Create `db.py`**

```python
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

engine: Engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
```

- [ ] **Step 3: Verify the engine connects**

Run: `uv run python -c "from app.db import engine; print(engine.connect().scalar(__import__('sqlalchemy').text('select 1')))"`
Expected: prints `1`.

- [ ] **Step 4: Commit**

```bash
git add backend/app/config.py backend/app/db.py
git commit -m "feat: settings and database engine wiring"
```

---

## Task 5: FastAPI app and health endpoint (TDD)

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_health.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_health.py`:

```python
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

Also create empty `backend/tests/__init__.py`:

```python
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_health.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="Åland Street View")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_health.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/main.py backend/tests/__init__.py backend/tests/test_health.py
git commit -m "feat: fastapi app with health endpoint"
```

---

## Task 6: Test database fixtures

**Files:**
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create `conftest.py`**

The fixture applies migrations once to the test DB, then wraps each test in a transaction that is rolled back, so tests do not pollute each other.

```python
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings

MIGRATIONS = sorted(Path("supabase/migrations").glob("*.sql"))


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(settings.test_database_url, pool_pre_ping=True)
    psql_url = settings.test_database_url.replace("+psycopg", "")
    for migration in MIGRATIONS:
        subprocess.run(
            ["psql", psql_url, "-v", "ON_ERROR_STOP=1", "-f", str(migration)],
            check=True,
        )
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    sess = Session(bind=connection)
    try:
        yield sess
    finally:
        sess.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def clean_db(session):
    session.execute(text("truncate captures, sequences, images, image_edges, processing_jobs cascade"))
    return session
```

- [ ] **Step 2: Verify fixtures load (collection only)**

Run: `uv run pytest backend/tests --collect-only`
Expected: tests are collected with no fixture import errors.

- [ ] **Step 3: Commit**

```bash
git add backend/tests/conftest.py
git commit -m "test: migration-applying test database fixtures"
```

---

## Task 7: Spatial image repository (TDD)

**Files:**
- Create: `backend/app/repositories/__init__.py`
- Create: `backend/app/repositories/images.py`
- Create: `backend/tests/test_images_repository.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_images_repository.py`:

```python
import uuid

from sqlalchemy import text

from app.repositories.images import images_in_bbox, insert_image


def _make_capture_and_sequence(session):
    capture_id = uuid.uuid4()
    sequence_id = uuid.uuid4()
    session.execute(
        text("insert into captures (id, status) values (:id, 'done')"),
        {"id": capture_id},
    )
    session.execute(
        text("insert into sequences (id, capture_id) values (:sid, :cid)"),
        {"sid": sequence_id, "cid": capture_id},
    )
    return sequence_id


def test_insert_and_query_image_in_bbox(clean_db):
    session = clean_db
    sequence_id = _make_capture_and_sequence(session)

    image_id = insert_image(
        session,
        sequence_id=sequence_id,
        seq_index=0,
        lon=19.9468,
        lat=60.0973,
        heading=90.0,
    )

    inside = images_in_bbox(session, min_lon=19.9, min_lat=60.0, max_lon=20.0, max_lat=60.2)
    assert image_id in [row.id for row in inside]

    outside = images_in_bbox(session, min_lon=10.0, min_lat=50.0, max_lon=11.0, max_lat=51.0)
    assert image_id not in [row.id for row in outside]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_images_repository.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.repositories.images'`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/repositories/__init__.py`:

```python
```

`backend/app/repositories/images.py`:

```python
import uuid
from collections.abc import Sequence

from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


def insert_image(
    session: Session,
    *,
    sequence_id: uuid.UUID,
    seq_index: int,
    lon: float,
    lat: float,
    heading: float | None = None,
) -> uuid.UUID:
    image_id = uuid.uuid4()
    session.execute(
        text(
            """
            insert into images (id, sequence_id, seq_index, geom, heading)
            values (
                :id, :sequence_id, :seq_index,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :heading
            )
            """
        ),
        {
            "id": image_id,
            "sequence_id": sequence_id,
            "seq_index": seq_index,
            "lon": lon,
            "lat": lat,
            "heading": heading,
        },
    )
    return image_id


def images_in_bbox(
    session: Session,
    *,
    min_lon: float,
    min_lat: float,
    max_lon: float,
    max_lat: float,
) -> Sequence[Row]:
    return session.execute(
        text(
            """
            select id, seq_index, heading
            from images
            where ST_Intersects(
                geom,
                ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)::geography
            )
            """
        ),
        {
            "min_lon": min_lon,
            "min_lat": min_lat,
            "max_lon": max_lon,
            "max_lat": max_lat,
        },
    ).all()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_images_repository.py -v`
Expected: PASS (both the inside and outside assertions hold).

- [ ] **Step 5: Run the full suite and lint**

Run: `uv run pytest -v && uv run ruff check .`
Expected: all tests pass, ruff reports no errors.

- [ ] **Step 6: Commit**

```bash
git add backend/app/repositories backend/tests/test_images_repository.py
git commit -m "feat: spatial image repository with bbox query"
```

---

## Self-Review

**Spec coverage (foundation slice):**
- Data model (captures, sequences, images, image_edges, processing_jobs + GiST index) → Task 3. ✓
- Idempotent migrations convention → Task 3 (all `if not exists` / guarded checks), verified in Step 5. ✓
- PostGIS geography(Point) + spatial bbox query → Tasks 3 and 7. ✓
- FastAPI backend baseline → Task 5. ✓
- Redis available for the later arq worker → Task 2. ✓
- Deferred to Plan 2: upload CLI, FFmpeg extraction, GPS matching, anonymization, graph build, Supabase Storage.
- Deferred to Plan 3: MVT tiles endpoint, MapillaryJS data-provider endpoints, Nuxt frontend.

**Placeholder scan:** No TBD/TODO; every code step contains complete, runnable content. Empty `__init__.py` files are intentional package markers, not placeholders.

**Type consistency:** `insert_image` returns `uuid.UUID` and the test compares against `row.id`; `images_in_bbox` selects `id` so the attribute exists. Migration column names (`seq_index`, `heading`, `geom`) match the repository SQL. Function names (`insert_image`, `images_in_bbox`) are identical across the test and the implementation.

**Note on Supabase client:** The user's convention prefers the Supabase client over raw SQL. This plan uses direct SQL for geometry and (in Plan 3) `ST_AsMVT`, which the REST client cannot express. The same SQL migrations apply unchanged to the Supabase Postgres instance in production, so the convention's intent (Supabase as the store, idempotent migrations) is preserved.
