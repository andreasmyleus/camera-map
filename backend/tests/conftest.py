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
    session.execute(
        text("truncate captures, sequences, images, image_edges, processing_jobs cascade")
    )
    return session
