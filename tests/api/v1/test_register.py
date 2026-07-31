from uuid import uuid4

from fastapi.testclient import TestClient


def test_register_user_success_and_duplicate(
    client: TestClient,
) -> None:
    email = f"user-{uuid4().hex}@example.com"

    payload = {
        "email": email,
        "full_name": "Test User",
        "password": "Password123",
    }

    response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert response.status_code == 201

    body = response.json()

    assert body["email"] == email
    assert body["full_name"] == "Test User"
    assert body["role"] == "MEMBER"
    assert body["is_active"] is True
    assert "password" not in body
    assert "hashed_password" not in body

    duplicate_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert duplicate_response.status_code == 409


def test_register_rejects_invalid_email(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "invalid-email",
            "full_name": "Test User",
            "password": "Password123",
        },
    )

    assert response.status_code == 422
