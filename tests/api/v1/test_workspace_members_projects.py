from uuid import uuid4

from fastapi.testclient import TestClient


def create_user(
    client: TestClient,
) -> tuple[int, str, dict[str, str]]:
    email = f"member-{uuid4().hex}@example.com"
    password = "Password123"
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Workspace Member",
            "password": password,
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200

    return (
        register_response.json()["id"],
        email,
        {"Authorization": f"Bearer {login_response.json()['access_token']}"},
    )


def create_workspace(client: TestClient, headers: dict[str, str]) -> int:
    response = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Product Team"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_owner_manages_workspace_members(client: TestClient) -> None:
    _, _, owner_headers = create_user(client)
    member_id, member_email, _ = create_user(client)
    workspace_id = create_workspace(client, owner_headers)

    add_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/members",
        headers=owner_headers,
        json={"email": member_email, "role": "VIEWER"},
    )
    assert add_response.status_code == 201
    assert add_response.json()["role"] == "VIEWER"

    role_response = client.patch(
        f"/api/v1/workspaces/{workspace_id}/members/{member_id}",
        headers=owner_headers,
        json={"role": "EDITOR"},
    )
    assert role_response.status_code == 200
    assert role_response.json()["role"] == "EDITOR"

    remove_response = client.delete(
        f"/api/v1/workspaces/{workspace_id}/members/{member_id}",
        headers=owner_headers,
    )
    assert remove_response.status_code == 204


def test_project_permissions_and_archive(client: TestClient) -> None:
    _, _, owner_headers = create_user(client)
    _, editor_email, editor_headers = create_user(client)
    _, viewer_email, viewer_headers = create_user(client)
    workspace_id = create_workspace(client, owner_headers)

    for email, role in ((editor_email, "EDITOR"), (viewer_email, "VIEWER")):
        response = client.post(
            f"/api/v1/workspaces/{workspace_id}/members",
            headers=owner_headers,
            json={"email": email, "role": role},
        )
        assert response.status_code == 201

    create_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=editor_headers,
        json={
            "name": "API Project",
            "description": "FastAPI backend",
        },
    )
    assert create_response.status_code == 201
    project_id = create_response.json()["id"]

    viewer_create = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=viewer_headers,
        json={"name": "Forbidden Project"},
    )
    assert viewer_create.status_code == 403

    list_response = client.get(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=viewer_headers,
    )
    assert list_response.status_code == 200
    assert any(item["id"] == project_id for item in list_response.json())

    archive_response = client.post(
        f"/api/v1/projects/{project_id}/archive",
        headers=owner_headers,
    )
    assert archive_response.status_code == 200
    assert archive_response.json()["status"] == "ARCHIVED"
