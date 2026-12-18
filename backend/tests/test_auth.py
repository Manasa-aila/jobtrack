import uuid

from fastapi.testclient import TestClient

from app.core.limiter import limiter
from app.core.security import create_token
from tests.conftest import register_and_login

BASE = "/api/v1/auth"


def test_register_and_duplicate(client: TestClient):
    r = client.post(f"{BASE}/register", json={"email": "A@Example.com", "password": "password123"})
    assert r.status_code == 201
    assert r.json()["email"] == "a@example.com"
    assert "password" not in r.text
    dup = client.post(f"{BASE}/register", json={"email": "a@example.com", "password": "password123"})
    assert dup.status_code == 409


def test_register_validation(client: TestClient):
    assert (
        client.post(f"{BASE}/register", json={"email": "nope", "password": "password123"}).status_code == 422
    )
    assert client.post(f"{BASE}/register", json={"email": "a@b.com", "password": "short"}).status_code == 422


def test_login_sets_httponly_refresh_cookie(client: TestClient):
    client.post(f"{BASE}/register", json={"email": "a@b.com", "password": "password123"})
    r = client.post(f"{BASE}/login", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 200
    assert r.json()["access_token"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "refresh_token" not in r.json()


def test_login_wrong_password_and_unknown_user(client: TestClient):
    client.post(f"{BASE}/register", json={"email": "a@b.com", "password": "password123"})
    assert (
        client.post(f"{BASE}/login", json={"email": "a@b.com", "password": "wrong-pass"}).status_code == 401
    )
    assert (
        client.post(f"{BASE}/login", json={"email": "x@b.com", "password": "password123"}).status_code == 401
    )


def test_protected_route(client: TestClient):
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    headers = register_and_login(client, "a@b.com")
    r = client.get("/api/v1/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "a@b.com"


def test_refresh_token_cannot_be_used_as_access_token(client: TestClient):
    register_and_login(client, "a@b.com")
    refresh = create_token(uuid.uuid4(), "refresh")
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {refresh}"}).status_code == 401


def test_refresh_flow(client: TestClient):
    register_and_login(client, "a@b.com")  # client keeps the cookie jar
    r = client.post(f"{BASE}/refresh")
    assert r.status_code == 200
    new_access = r.json()["access_token"]
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {new_access}"}).status_code == 200


def test_refresh_without_cookie_or_with_access_token(client: TestClient):
    assert client.post(f"{BASE}/refresh").status_code == 401
    client.cookies.set("refresh_token", create_token(uuid.uuid4(), "access"), path="/api/v1/auth")
    assert client.post(f"{BASE}/refresh").status_code == 401


def test_login_is_rate_limited(client: TestClient):
    client.post(f"{BASE}/register", json={"email": "a@b.com", "password": "password123"})
    limiter.enabled = True
    limiter.reset()
    codes = [
        client.post(f"{BASE}/login", json={"email": "a@b.com", "password": "wrong-pass"}).status_code
        for _ in range(7)
    ]
    assert codes[:5] == [401] * 5
    assert codes[5:] == [429, 429]
    r = client.post(f"{BASE}/login", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 429 and "detail" in r.json()
