"""
Pytest configuration and shared fixtures.

Uses an in-memory SQLite database so no external PostgreSQL instance is needed.
The GUID custom type handles the UUID<->CHAR(32) mapping automatically.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.session import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Fresh schema for every test function."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """TestClient wired to the in-memory test database."""
    def override_get_db():
        # Always yield the same session so the test can inspect state,
        # but expire-on-commit so objects are re-fetched cleanly.
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Data fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def user1_data():
    return {"username": "alice", "email": "alice@example.com", "password": "password123"}


@pytest.fixture
def user2_data():
    return {"username": "bob", "email": "bob@example.com", "password": "password123"}


@pytest.fixture
def user3_data():
    return {"username": "carol", "email": "carol@example.com", "password": "password123"}


@pytest.fixture
def test_user_data(user1_data):
    return user1_data


@pytest.fixture
def test_project_data():
    return {"name": "Test Project", "description": "A test project"}


@pytest.fixture
def test_task_data():
    return {
        "title": "Test Task",
        "description": "A test task",
        "status": "todo",
        "priority": "medium",
    }


# ---------------------------------------------------------------------------
# Helper functions (not fixtures)
# ---------------------------------------------------------------------------

def register(client, user_data) -> dict:
    """Register a user and return the full token response dict."""
    r = client.post("/api/auth/register", json=user_data)
    assert r.status_code == 201, r.text
    return r.json()


def login(client, email, password) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
