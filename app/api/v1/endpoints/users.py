from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.responses import AUTHENTICATED_RESPONSES, MUTATION_RESPONSES
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.user import (
    ChangePasswordRequest,
    UserResponse,
    UserUpdate,
)
from app.services.user import (
    IncorrectPasswordError,
    SamePasswordError,
    UserService,
)

router = APIRouter()


@router.get(
    "/me",
    response_model=UserResponse,
    responses=AUTHENTICATED_RESPONSES,
)
async def get_my_profile(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
    responses=AUTHENTICATED_RESPONSES,
)
async def update_my_profile(
    data: UserUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return await UserService(session).update_profile(current_user, data)


@router.post(
    "/me/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def change_my_password(
    data: ChangePasswordRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await UserService(session).change_password(current_user, data)
    except IncorrectPasswordError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        ) from exc
    except SamePasswordError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different",
        ) from exc
