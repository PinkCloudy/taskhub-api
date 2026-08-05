from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.responses import REGISTER_RESPONSES, TOKEN_RESPONSES
from app.core.config import get_settings
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.auth import (
    AccessTokenResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserLogin,
)
from app.schemas.user import UserResponse
from app.services.auth import (
    AuthService,
    EmailAlreadyExistsError,
    InvalidRefreshTokenError,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    responses=REGISTER_RESPONSES,
)
async def register_user(
    data: RegisterRequest,
    session: Annotated[
        AsyncSession,
        Depends(get_db_session),
    ],
) -> User:
    service = AuthService(session)

    try:
        return await service.register_user(data)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
    responses=TOKEN_RESPONSES,
)
async def login(
    data: UserLogin,
    session: Annotated[
        AsyncSession,
        Depends(get_db_session),
    ],
) -> TokenResponse:
    auth_service = AuthService(session)

    user = await auth_service.authenticate_user(
        email=str(data.email),
        password=data.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    settings = get_settings()
    access_token, refresh_token = await auth_service.issue_tokens(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    responses=TOKEN_RESPONSES,
)
async def refresh_access_token(
    data: RefreshTokenRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AccessTokenResponse:
    service = AuthService(session)

    try:
        access_token = await service.refresh_access_token(data.refresh_token)
    except InvalidRefreshTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked refresh token",
        ) from exc

    settings = get_settings()
    return AccessTokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=TOKEN_RESPONSES,
)
async def logout(
    data: RefreshTokenRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    service = AuthService(session)

    try:
        await service.revoke_refresh_token(data.refresh_token)
    except InvalidRefreshTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked refresh token",
        ) from exc
