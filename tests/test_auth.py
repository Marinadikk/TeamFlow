"""Authentication workflow tests."""
import pytest
from fastapi import status

from tests.conftest import register, login, auth_headers


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def test_register_success(client, user1_data):
    r = client.post("/api/auth/register", json=user1_data)
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


def test_register_duplicate_email(client, user1_data):
    client.post("/api/auth/register", json=user1_data)
    r = client.post("/api/auth/register", json=user1_data)
    assert r.status_code == status.HTTP_409_CONFLICT
    assert r.json()["code"] == "EMAIL_EXISTS"


def test_register_weak_password(client):
    r = client.post(
        "/api/auth/register",
        json={"username": "u", "email": "u@example.com", "password": "short"},
    )
    assert r.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_register_invalid_email(client):
    r = client.post(
        "/api/auth/register",
        json={"username": "u", "email": "not-an-email", "password": "password123"},
    )
    assert r.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def test_login_success(client, user1_data):
    register(client, user1_data)
    r = client.post(
        "/api/auth/login",
        json={"email": user1_data["email"], "password": user1_data["password"]},
    )
    assert r.status_code == status.HTTP_200_OK
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" in body


def test_login_wrong_password(client, user1_data):
    register(client, user1_data)
    r = client.post(
        "/api/auth/login",
        json={"email": user1_data["email"], "password": "wrongpassword"},
    )
    assert r.status_code == status.HTTP_401_UNAUTHORIZED
    assert r.json()["code"] == "INVALID_CREDENTIALS"


def test_login_nonexistent_email(client):
    r = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "whatever"},
    )
    assert r.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Current user profile
# ---------------------------------------------------------------------------

def test_get_current_user(client, user1_data):
    tokens = register(client, user1_data)
    r = client.get("/api/users/me", headers=auth_headers(tokens["access_token"]))
    assert r.status_code == status.HTTP_200_OK
    body = r.json()
    assert body["email"] == user1_data["email"]
    assert body["username"] == user1_data["username"]
    assert "password_hash" not in body  # Must never be exposed


def test_get_current_user_no_token(client):
    r = client.get("/api/users/me")
    # HTTPBearer returns 403 when no credentials are provided
    assert r.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


def test_get_current_user_invalid_token(client):
    r = client.get("/api/users/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert r.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# Token refresh and revocation
# ---------------------------------------------------------------------------

def test_refresh_token(client, user1_data):
    tokens = register(client, user1_data)
    r = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == status.HTTP_200_OK
    body = r.json()
    assert "access_token" in body
    # New access token must be usable
    r2 = client.get("/api/users/me", headers=auth_headers(body["access_token"]))
    assert r2.status_code == status.HTTP_200_OK


def test_logout_revokes_refresh_token(client, user1_data):
    tokens = register(client, user1_data)
    r = client.post("/api/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == status.HTTP_204_NO_CONTENT
    # Revoked token must no longer work
    r2 = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r2.status_code == status.HTTP_401_UNAUTHORIZED
    assert r2.json()["code"] == "TOKEN_REVOKED"
