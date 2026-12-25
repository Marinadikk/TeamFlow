"""Project management and RBAC tests."""
import pytest
from fastapi import status

from tests.conftest import register, auth_headers


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_project(client, token, data=None):
    data = data or {"name": "My Project", "description": "desc"}
    r = client.post("/api/projects", json=data, headers=auth_headers(token))
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------------------------
# Project CRUD
# ---------------------------------------------------------------------------

def test_create_project(client, user1_data, test_project_data):
    tokens = register(client, user1_data)
    r = client.post(
        "/api/projects",
        json=test_project_data,
        headers=auth_headers(tokens["access_token"]),
    )
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["name"] == test_project_data["name"]
    assert "id" in body
    assert "owner_id" in body


def test_list_user_projects(client, user1_data, test_project_data):
    tokens = register(client, user1_data)
    create_project(client, tokens["access_token"], test_project_data)
    r = client.get("/api/projects", headers=auth_headers(tokens["access_token"]))
    assert r.status_code == status.HTTP_200_OK
    body = r.json()
    assert len(body) == 1
    assert body[0]["name"] == test_project_data["name"]


def test_get_project(client, user1_data, test_project_data):
    tokens = register(client, user1_data)
    proj = create_project(client, tokens["access_token"], test_project_data)
    r = client.get(f"/api/projects/{proj['id']}", headers=auth_headers(tokens["access_token"]))
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["id"] == proj["id"]


def test_update_project(client, user1_data, test_project_data):
    tokens = register(client, user1_data)
    proj = create_project(client, tokens["access_token"], test_project_data)
    r = client.patch(
        f"/api/projects/{proj['id']}",
        json={"name": "Renamed"},
        headers=auth_headers(tokens["access_token"]),
    )
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["name"] == "Renamed"


def test_delete_project(client, user1_data, test_project_data):
    tokens = register(client, user1_data)
    proj = create_project(client, tokens["access_token"], test_project_data)
    r = client.delete(
        f"/api/projects/{proj['id']}",
        headers=auth_headers(tokens["access_token"]),
    )
    assert r.status_code == status.HTTP_204_NO_CONTENT
    r2 = client.get(
        f"/api/projects/{proj['id']}",
        headers=auth_headers(tokens["access_token"]),
    )
    assert r2.status_code == status.HTTP_404_NOT_FOUND


# ---------------------------------------------------------------------------
# Project access control (IDOR prevention)
# ---------------------------------------------------------------------------

def test_non_member_cannot_access_project(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)
    r = client.get(f"/api/projects/{proj['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_403_FORBIDDEN


def test_non_member_cannot_update_project(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)
    r = client.patch(
        f"/api/projects/{proj['id']}",
        json={"name": "Hacked"},
        headers=auth_headers(t2),
    )
    assert r.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Member management
# ---------------------------------------------------------------------------

def test_add_project_member(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    register(client, user2_data)
    proj = create_project(client, t1, test_project_data)
    r = client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["email"] == user2_data["email"]
    assert body["role"] == "member"


def test_add_member_already_member(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    register(client, user2_data)
    proj = create_project(client, t1, test_project_data)
    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    r = client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_400_BAD_REQUEST


def test_member_role_gives_access(client, user1_data, user2_data, test_project_data):
    """Added member can view the project."""
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)
    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    r = client.get(f"/api/projects/{proj['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_200_OK


def test_member_cannot_delete_project(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)
    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    r = client.delete(f"/api/projects/{proj['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_403_FORBIDDEN


def test_admin_cannot_delete_project(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)
    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "admin"},
        headers=auth_headers(t1),
    )
    r = client.delete(f"/api/projects/{proj['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_403_FORBIDDEN


def test_cannot_remove_owner_via_member_endpoint(
    client, user1_data, user2_data, test_project_data
):
    """Removing an owner must be blocked regardless of requester's role."""
    t1 = register(client, user1_data)["access_token"]
    r1 = client.get("/api/users/me", headers=auth_headers(t1))
    owner_id = r1.json()["id"]

    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1, test_project_data)

    # Promote user2 to admin so they can call the remove endpoint
    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "admin"},
        headers=auth_headers(t1),
    )
    r = client.delete(
        f"/api/projects/{proj['id']}/members/{owner_id}",
        headers=auth_headers(t2),
    )
    assert r.status_code == status.HTTP_400_BAD_REQUEST
    assert r.json()["code"] == "CANNOT_REMOVE_OWNER"


def test_update_member_role(client, user1_data, user2_data, test_project_data):
    t1 = register(client, user1_data)["access_token"]
    r2 = register(client, user2_data)
    t2 = r2["access_token"]
    proj = create_project(client, t1, test_project_data)
    r2_id = client.get("/api/users/me", headers=auth_headers(t2)).json()["id"]

    client.post(
        f"/api/projects/{proj['id']}/members",
        json={"email": user2_data["email"], "role": "member"},
        headers=auth_headers(t1),
    )
    r = client.patch(
        f"/api/projects/{proj['id']}/members/{r2_id}",
        json={"role": "admin"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["role"] == "admin"
