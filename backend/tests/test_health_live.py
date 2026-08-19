import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import app


LIVE_DATABASE_URL = os.getenv("LIVE_DATABASE_URL")


@pytest.mark.skipif(
    not LIVE_DATABASE_URL,
    reason="Set LIVE_DATABASE_URL to run the PostgreSQL health integration test",
)
def test_health_queries_live_postgresql():
    if not LIVE_DATABASE_URL.startswith("postgresql"):
        pytest.fail("LIVE_DATABASE_URL must be a PostgreSQL SQLAlchemy URL")

    live_engine = create_engine(LIVE_DATABASE_URL, pool_pre_ping=True)
    live_session = sessionmaker(bind=live_engine, autoflush=False, autocommit=False)

    def override_live_db():
        with live_session() as db:
            yield db

    app.dependency_overrides[get_db] = override_live_db
    try:
        response = TestClient(app).get("/health")
    finally:
        app.dependency_overrides.clear()
        live_engine.dispose()

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ok"
