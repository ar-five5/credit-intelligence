import os

# Must be set before any `app.*` module is imported (app.config validates eagerly on first use).
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production-use-only-32bytes-plus")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import hash_password
from app.db import Base, get_db
from app.main import app
from app.models import User

# A single shared in-memory SQLite connection (StaticPool) so tables created in one
# session are visible to others within the same test — plain sqlite:///:memory: gives
# each connection its own empty DB, which silently breaks cross-session visibility.
TEST_ENGINE = create_engine(
    "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)

SEEDED_USERS = {
    "officer": ("officer1", "Officer@123"),
    "compliance": ("compliance1", "Compliance@123"),
    "admin": ("admin1", "Admin@123"),
}


@pytest.fixture()
def db_session():
    Base.metadata.create_all(TEST_ENGINE)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(TEST_ENGINE)


@pytest.fixture()
def client(db_session):
    for role, (username, password) in SEEDED_USERS.items():
        db_session.add(User(username=username, password_hash=hash_password(password), role=role))
    db_session.commit()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def auth_headers(client: TestClient, role: str = "officer") -> dict:
    username, password = SEEDED_USERS[role]
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
