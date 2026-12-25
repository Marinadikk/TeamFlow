"""Task management, history, comments, search, and filtering tests."""
import pytest
from fastapi import status

from tests.conftest import register, auth_headers


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_project(client, token, name="Project"):
    r = client.post(
        "/api/projects", json={"name": name}, headers=auth_headers(token)
    )
    assert r.status_code == 201, r.text
    return r.json()


def add_member(client, owner_token, project_id, email, role="member"):
    r = client.post(
        f"/api/projects/{project_id}/members",
        json={"email": email, "role": role},
        headers=auth_headers(owner_token),
    )
    assert r.status_code == 201, r.text
    return r.json()


def create_task(client, token, project_id, **kwargs):
    payload = {"title": "Task", "status": "todo", "priority": "medium", **kwargs}
    r = client.post(
        f"/api/projects/{project_id}/tasks",
        json=payload,
        headers=auth_headers(token),
    )
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------------------------
# Task CRUD
# ---------------------------------------------------------------------------

def test_create_task(client, user1_data, test_task_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    r = client.post(
        f"/api/projects/{proj['id']}/tasks",
        json=test_task_data,
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_201_CREATED
    body = r.json()
    assert body["title"] == test_task_data["title"]
    assert body["status"] == test_task_data["status"]
    assert body["priority"] == test_task_data["priority"]


def test_get_task(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"], title="Specific Task")
    r = client.get(f"/api/tasks/{task['id']}", headers=auth_headers(t1))
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["id"] == task["id"]


def test_list_project_tasks(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    create_task(client, t1, proj["id"], title="T1")
    create_task(client, t1, proj["id"], title="T2")
    r = client.get(f"/api/projects/{proj['id']}/tasks", headers=auth_headers(t1))
    assert r.status_code == status.HTTP_200_OK
    body = r.json()
    assert body["total"] == 2
    assert len(body["tasks"]) == 2


def test_update_task(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    r = client.patch(
        f"/api/tasks/{task['id']}",
        json={"title": "Updated Title"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["title"] == "Updated Title"


def test_delete_task_by_owner(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    r = client.delete(f"/api/tasks/{task['id']}", headers=auth_headers(t1))
    assert r.status_code == status.HTTP_204_NO_CONTENT


def test_member_cannot_delete_task(client, user1_data, user2_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1)
    add_member(client, t1, proj["id"], user2_data["email"], role="member")
    task = create_task(client, t1, proj["id"])
    r = client.delete(f"/api/tasks/{task['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------

def test_assign_task_to_project_member(client, user1_data, user2_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    u2_id = client.get("/api/users/me", headers=auth_headers(t2)).json()["id"]
    proj = create_project(client, t1)
    add_member(client, t1, proj["id"], user2_data["email"])
    r = client.post(
        f"/api/projects/{proj['id']}/tasks",
        json={"title": "Assigned Task", "assignee_id": u2_id, "status": "todo", "priority": "low"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_201_CREATED
    assert r.json()["assignee_id"] == u2_id


def test_assign_task_to_non_member_rejected(client, user1_data, user2_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    u2_id = client.get("/api/users/me", headers=auth_headers(t2)).json()["id"]
    proj = create_project(client, t1)
    # user2 is NOT a project member
    r = client.post(
        f"/api/projects/{proj['id']}/tasks",
        json={"title": "Bad assign", "assignee_id": u2_id, "status": "todo", "priority": "low"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_400_BAD_REQUEST
    assert r.json()["code"] == "INVALID_ASSIGNEE"


# ---------------------------------------------------------------------------
# Task history
# ---------------------------------------------------------------------------

def test_task_history_recorded_on_status_change(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    client.patch(
        f"/api/tasks/{task['id']}",
        json={"status": "in_progress"},
        headers=auth_headers(t1),
    )
    r = client.get(f"/api/tasks/{task['id']}/history", headers=auth_headers(t1))
    assert r.status_code == status.HTTP_200_OK
    history = r.json()
    assert len(history) >= 1
    status_entry = next((h for h in history if h["field_name"] == "status"), None)
    assert status_entry is not None
    assert status_entry["old_value"] == "todo"
    assert status_entry["new_value"] == "in_progress"


def test_task_history_multiple_fields(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"], title="Original")
    client.patch(
        f"/api/tasks/{task['id']}",
        json={"title": "Changed", "priority": "high"},
        headers=auth_headers(t1),
    )
    r = client.get(f"/api/tasks/{task['id']}/history", headers=auth_headers(t1))
    history = r.json()
    fields = {h["field_name"] for h in history}
    assert "title" in fields
    assert "priority" in fields


def test_no_history_when_nothing_changed(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    # Update with the same status (no change)
    client.patch(
        f"/api/tasks/{task['id']}",
        json={"status": "todo"},
        headers=auth_headers(t1),
    )
    r = client.get(f"/api/tasks/{task['id']}/history", headers=auth_headers(t1))
    assert r.json() == []


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

def test_add_and_get_comment(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    r = client.post(
        f"/api/tasks/{task['id']}/comments",
        json={"content": "Hello world"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_201_CREATED
    r2 = client.get(f"/api/tasks/{task['id']}/comments", headers=auth_headers(t1))
    assert r2.status_code == status.HTTP_200_OK
    assert r2.json()[0]["content"] == "Hello world"


def test_edit_own_comment(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    c = client.post(
        f"/api/tasks/{task['id']}/comments",
        json={"content": "Original"},
        headers=auth_headers(t1),
    ).json()
    r = client.patch(
        f"/api/comments/{c['id']}",
        json={"content": "Updated"},
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_200_OK
    assert r.json()["content"] == "Updated"


def test_cannot_edit_others_comment(client, user1_data, user2_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1)
    add_member(client, t1, proj["id"], user2_data["email"])
    task = create_task(client, t1, proj["id"])
    c = client.post(
        f"/api/tasks/{task['id']}/comments",
        json={"content": "Owner comment"},
        headers=auth_headers(t1),
    ).json()
    r = client.patch(
        f"/api/comments/{c['id']}",
        json={"content": "Hacked"},
        headers=auth_headers(t2),
    )
    assert r.status_code == status.HTTP_403_FORBIDDEN


def test_admin_can_delete_any_comment(client, user1_data, user2_data, user3_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    t3 = register(client, user3_data)["access_token"]
    proj = create_project(client, t1)
    add_member(client, t1, proj["id"], user2_data["email"], role="admin")
    add_member(client, t1, proj["id"], user3_data["email"], role="member")
    task = create_task(client, t1, proj["id"])
    c = client.post(
        f"/api/tasks/{task['id']}/comments",
        json={"content": "Member comment"},
        headers=auth_headers(t3),
    ).json()
    # admin deletes member's comment
    r = client.delete(f"/api/comments/{c['id']}", headers=auth_headers(t2))
    assert r.status_code == status.HTTP_204_NO_CONTENT


def test_non_member_cannot_comment(client, user1_data, user2_data):
    t1 = register(client, user1_data)["access_token"]
    t2 = register(client, user2_data)["access_token"]
    proj = create_project(client, t1)
    task = create_task(client, t1, proj["id"])
    r = client.post(
        f"/api/tasks/{task['id']}/comments",
        json={"content": "Intruder"},
        headers=auth_headers(t2),
    )
    assert r.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Filtering and sorting
# ---------------------------------------------------------------------------

def test_filter_by_status(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    create_task(client, t1, proj["id"], title="T1", status="todo")
    create_task(client, t1, proj["id"], title="T2", status="in_progress")
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?status=todo",
        headers=auth_headers(t1),
    )
    body = r.json()
    assert body["total"] == 1
    assert body["tasks"][0]["status"] == "todo"


def test_filter_by_priority(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    create_task(client, t1, proj["id"], title="Low", priority="low")
    create_task(client, t1, proj["id"], title="High", priority="high")
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?priority=high",
        headers=auth_headers(t1),
    )
    body = r.json()
    assert body["total"] == 1
    assert body["tasks"][0]["priority"] == "high"


def test_search_by_title(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    create_task(client, t1, proj["id"], title="Fix login bug")
    create_task(client, t1, proj["id"], title="New feature")
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?search=login",
        headers=auth_headers(t1),
    )
    body = r.json()
    assert body["total"] == 1
    assert "login" in body["tasks"][0]["title"].lower()


def test_search_by_description(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    create_task(client, t1, proj["id"], title="Task A", description="database migration")
    create_task(client, t1, proj["id"], title="Task B", description="frontend update")
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?search=migration",
        headers=auth_headers(t1),
    )
    assert r.json()["total"] == 1


def test_pagination(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    for i in range(5):
        create_task(client, t1, proj["id"], title=f"Task {i}")
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?page=1&limit=2",
        headers=auth_headers(t1),
    )
    body = r.json()
    assert body["total"] == 5
    assert body["pages"] == 3
    assert len(body["tasks"]) == 2


def test_max_limit_enforced(client, user1_data):
    """limit > 100 must be capped at 100 (FastAPI rejects it via Query(le=100))."""
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?limit=200",
        headers=auth_headers(t1),
    )
    # FastAPI Query validator rejects > 100 with 422
    assert r.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_invalid_sort_field_rejected(client, user1_data):
    t1 = register(client, user1_data)["access_token"]
    proj = create_project(client, t1)
    r = client.get(
        f"/api/projects/{proj['id']}/tasks?sort_by=DROP TABLE",
        headers=auth_headers(t1),
    )
    assert r.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
