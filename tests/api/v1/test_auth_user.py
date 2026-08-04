from uuid import uuid4

from fastapi.testclient import TestClient


def create_user_and_login(
    client: TestClient,
) -> tuple[str, str, dict[str, str]]:
    email = f"auth-{uuid4().hex}@example.com"
    password = "Password123"
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Auth User",
            "password": password,
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    body = login_response.json()

    return (
        email,
        body["refresh_token"],
        {"Authorization": f"Bearer {body['access_token']}"},
    )


def test_refresh_and_logout(client: TestClient) -> None:
    _, refresh_token, _ = create_user_and_login(client)

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert logout_response.status_code == 204

    revoked_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert revoked_response.status_code == 401


def test_update_profile_and_change_password(client: TestClient) -> None:
    email, _, headers = create_user_and_login(client)

    update_response = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Updated User"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["full_name"] == "Updated User"

    password_response = client.post(
        "/api/v1/users/me/change-password",
        headers=headers,
        json={
            "current_password": "Password123",
            "new_password": "NewPassword123",
        },
    )
    assert password_response.status_code == 204

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "NewPassword123"},
    )
    assert new_login.status_code == 200
