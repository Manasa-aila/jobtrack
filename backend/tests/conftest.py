from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.limiter import limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture(autouse=True)
def _no_rate_limit():
    # Tests log in many times from one "IP"; the limiter has its own dedicated test.
    limiter.enabled = False
    limiter.reset()
    yield
    limiter.enabled = False


@pytest.fixture()
def session_factory() -> Iterator[sessionmaker]:
    # In-memory SQLite keeps tests fast and dependency-free; the schema is portable.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture()
def client(session_factory: sessionmaker) -> Iterator[TestClient]:
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_and_login(client: TestClient, email: str, password: str = "password123") -> dict[str, str]:
    """Return Authorization headers for a freshly registered user."""
    assert (
        client.post("/api/v1/auth/register", json={"email": email, "password": password}).status_code == 201
    )
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
