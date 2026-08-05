from typing import Any

from app.schemas.common import ErrorResponse

REGISTER_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        "model": ErrorResponse,
        "description": "The email address is already registered",
    },
}

TOKEN_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {
        "model": ErrorResponse,
        "description": "The credentials or refresh token are invalid",
    },
    403: {
        "model": ErrorResponse,
        "description": "The user account is inactive",
    },
}

AUTHENTICATED_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {
        "model": ErrorResponse,
        "description": "Missing, invalid, or expired access token",
    },
    403: {
        "model": ErrorResponse,
        "description": "The authenticated user is not allowed to perform this action",
    },
}

RESOURCE_RESPONSES: dict[int | str, dict[str, Any]] = {
    **AUTHENTICATED_RESPONSES,
    404: {
        "model": ErrorResponse,
        "description": "The requested resource does not exist",
    },
}

MUTATION_RESPONSES: dict[int | str, dict[str, Any]] = {
    **RESOURCE_RESPONSES,
    400: {
        "model": ErrorResponse,
        "description": "The request violates a business rule",
    },
    409: {
        "model": ErrorResponse,
        "description": "The request conflicts with the current resource state",
    },
}
