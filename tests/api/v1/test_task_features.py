from uuid import uuid4

from fastapi.testclient import TestClient


def create_user(
    client: TestClient,
) -> tuple[int, str, dict[str, str]]:
    email = f"task-user-{uuid4().hex}@example.com"
    password = "Password123"
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Task User",
            "password": password,
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    return register_response.json()["id"], email, headers


def create_workspace_and_project(
    client: TestClient,
    owner_headers: dict[str, str],
) -> tuple[int, int]:
    workspace_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": f"Tasks {uuid4().hex[:8]}"},
    )
    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    project_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": f"Project {uuid4().hex[:8]}"},
    )
    assert project_response.status_code == 201
    return workspace_id, project_response.json()["id"]


def add_member(
    client: TestClient,
    *,
    workspace_id: int,
    owner_headers: dict[str, str],
    email: str,
    role: str,
) -> None:
    response = client.post(
        f"/api/v1/workspaces/{workspace_id}/members",
        headers=owner_headers,
        json={"email": email, "role": role},
    )
    assert response.status_code == 201


def test_task_crud_filter_pagination_and_rbac(client: TestClient) -> None:
    _, _, owner_headers = create_user(client)
    _, editor_email, editor_headers = create_user(client)
    viewer_id, viewer_email, viewer_headers = create_user(client)
    workspace_id, project_id = create_workspace_and_project(client, owner_headers)

    add_member(
        client,
        workspace_id=workspace_id,
        owner_headers=owner_headers,
        email=editor_email,
        role="EDITOR",
    )
    add_member(
        client,
        workspace_id=workspace_id,
        owner_headers=owner_headers,
        email=viewer_email,
        role="VIEWER",
    )

    create_response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=editor_headers,
        json={
            "title": "Implement task filters",
            "description": "Filter by status, priority and assignee",
            "assignee_id": viewer_id,
            "status": "IN_PROGRESS",
            "priority": "HIGH",
            "due_date": "2026-08-10T09:00:00Z",
        },
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    viewer_update = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=viewer_headers,
        json={"status": "DONE"},
    )
    assert viewer_update.status_code == 403

    list_response = client.get(
        f"/api/v1/projects/{project_id}/tasks",
        headers=viewer_headers,
        params={
            "status": "IN_PROGRESS",
            "priority": "HIGH",
            "assignee_id": viewer_id,
            "page": 1,
            "limit": 1,
        },
    )
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert list_response.json()["pages"] == 1
    assert list_response.json()["items"][0]["id"] == task_id

    update_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=editor_headers,
        json={"status": "DONE", "priority": "URGENT"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "DONE"
    assert update_response.json()["priority"] == "URGENT"

    delete_response = client.delete(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
    )
    assert delete_response.status_code == 204

    get_response = client.get(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
    )
    assert get_response.status_code == 404


def test_labels_comments_archive_and_project_delete(client: TestClient) -> None:
    _, _, owner_headers = create_user(client)
    _, editor_email, editor_headers = create_user(client)
    _, viewer_email, viewer_headers = create_user(client)
    workspace_id, project_id = create_workspace_and_project(client, owner_headers)

    add_member(
        client,
        workspace_id=workspace_id,
        owner_headers=owner_headers,
        email=editor_email,
        role="EDITOR",
    )
    add_member(
        client,
        workspace_id=workspace_id,
        owner_headers=owner_headers,
        email=viewer_email,
        role="VIEWER",
    )

    task_response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=editor_headers,
        json={"title": "Review API", "priority": "MEDIUM"},
    )
    assert task_response.status_code == 201
    task_id = task_response.json()["id"]

    label_response = client.post(
        f"/api/v1/projects/{project_id}/labels",
        headers=editor_headers,
        json={"name": "backend", "color": "#3366FF"},
    )
    assert label_response.status_code == 201
    label_id = label_response.json()["id"]

    attach_response = client.post(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=editor_headers,
    )
    assert attach_response.status_code == 201

    comment_response = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=viewer_headers,
        json={"content": "Please add one more test."},
    )
    assert comment_response.status_code == 201
    comment_id = comment_response.json()["id"]

    comments_response = client.get(
        f"/api/v1/tasks/{task_id}/comments",
        headers=viewer_headers,
    )
    assert comments_response.status_code == 200
    assert comments_response.json()[0]["id"] == comment_id

    delete_comment_response = client.delete(
        f"/api/v1/comments/{comment_id}",
        headers=editor_headers,
    )
    assert delete_comment_response.status_code == 204

    archive_response = client.post(
        f"/api/v1/projects/{project_id}/archive",
        headers=owner_headers,
    )
    assert archive_response.status_code == 200

    archived_create = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=editor_headers,
        json={"title": "Must be rejected"},
    )
    assert archived_create.status_code == 409

    delete_project_response = client.delete(
        f"/api/v1/projects/{project_id}",
        headers=owner_headers,
    )
    assert delete_project_response.status_code == 204
