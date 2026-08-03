from uuid import uuid4

from fastapi.testclient import TestClient


def register_and_login(
    client: TestClient,
) -> tuple[int, dict[str, str]]:
    email = f"workspace-{uuid4().hex}@example.com"
    password = "Password123"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Workspace User",
            "password": password,
        },
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200

    user_id = register_response.json()["id"]
    token = login_response.json()["access_token"]

    return user_id, {
        "Authorization": f"Bearer {token}",
    }


def test_create_and_get_workspace(
    client: TestClient,
) -> None:
    user_id, headers = register_and_login(client)

    create_response = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={
            "name": "Backend Team",
        },
    )

    assert create_response.status_code == 201

    body = create_response.json()

    assert body["name"] == "Backend Team"
    assert body["owner_id"] == user_id

    get_response = client.get(
        f"/api/v1/workspaces/{body['id']}",
        headers=headers,
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == body["id"]


def test_workspace_requires_authentication(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/workspaces",
        json={
            "name": "Backend Team",
        },
    )

    assert response.status_code == 401


def test_non_member_cannot_get_workspace(
    client: TestClient,
) -> None:
    _, owner_headers = register_and_login(client)
    _, outsider_headers = register_and_login(client)

    create_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={
            "name": "Private Workspace",
        },
    )

    assert create_response.status_code == 201

    workspace_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/workspaces/{workspace_id}",
        headers=outsider_headers,
    )

    assert response.status_code == 403


def test_workspace_rejects_invalid_name(
    client: TestClient,
) -> None:
    _, headers = register_and_login(client)

    response = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={
            "name": " ",
        },
    )

    assert response.status_code == 422
