from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.user import User
from app.schemas.auth import RegisterRequest
from app.schemas.user import UserResponse
from app.services.auth import AuthService, EmailAlreadyExistsError

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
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