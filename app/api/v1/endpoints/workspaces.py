from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.responses import (
    AUTHENTICATED_RESPONSES,
    MUTATION_RESPONSES,
    RESOURCE_RESPONSES,
)
from app.db.session import get_db_session
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceMemberCreate,
    WorkspaceMemberResponse,
    WorkspaceMemberUpdate,
    WorkspaceResponse,
    WorkspaceUpdate,
)
from app.services.workspace import (
    WorkspaceAccessDeniedError,
    WorkspaceMemberAlreadyExistsError,
    WorkspaceMemberNotFoundError,
    WorkspaceNotFoundError,
    WorkspaceOwnerProtectedError,
    WorkspaceService,
    WorkspaceUserNotFoundError,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


def workspace_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, WorkspaceNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Workspace not found")
    if isinstance(exc, WorkspaceAccessDeniedError):
        return HTTPException(status.HTTP_403_FORBIDDEN, "Workspace access denied")
    if isinstance(exc, WorkspaceUserNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if isinstance(exc, WorkspaceMemberAlreadyExistsError):
        return HTTPException(status.HTTP_409_CONFLICT, "User is already a member")
    if isinstance(exc, WorkspaceMemberNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Member not found")
    if isinstance(exc, WorkspaceOwnerProtectedError):
        return HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Workspace owner cannot be modified or removed",
        )
    return HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Unexpected error")


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
    responses=AUTHENTICATED_RESPONSES,
)
async def create_workspace(
    data: WorkspaceCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Workspace:
    return await WorkspaceService(session).create_workspace(
        data=data,
        owner_id=current_user.id,
    )


@router.get(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
    responses=RESOURCE_RESPONSES,
)
async def get_workspace(
    workspace_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Workspace:
    try:
        return await WorkspaceService(session).get_workspace(
            workspace_id=workspace_id,
            user_id=current_user.id,
        )
    except (WorkspaceNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise workspace_http_exception(exc) from exc


@router.patch(
    "/{workspace_id}",
    response_model=WorkspaceResponse,
    responses=MUTATION_RESPONSES,
)
async def update_workspace(
    workspace_id: int,
    data: WorkspaceUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Workspace:
    try:
        return await WorkspaceService(session).update_workspace(
            workspace_id=workspace_id,
            user_id=current_user.id,
            data=data,
        )
    except (WorkspaceNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise workspace_http_exception(exc) from exc


@router.delete(
    "/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def delete_workspace(
    workspace_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await WorkspaceService(session).delete_workspace(
            workspace_id=workspace_id,
            user_id=current_user.id,
        )
    except (WorkspaceNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise workspace_http_exception(exc) from exc


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED,
    responses=MUTATION_RESPONSES,
)
async def add_workspace_member(
    workspace_id: int,
    data: WorkspaceMemberCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceMember:
    try:
        return await WorkspaceService(session).add_member(
            workspace_id=workspace_id,
            actor_id=current_user.id,
            data=data,
        )
    except (
        WorkspaceNotFoundError,
        WorkspaceAccessDeniedError,
        WorkspaceUserNotFoundError,
        WorkspaceMemberAlreadyExistsError,
    ) as exc:
        raise workspace_http_exception(exc) from exc


@router.patch(
    "/{workspace_id}/members/{user_id}",
    response_model=WorkspaceMemberResponse,
    responses=MUTATION_RESPONSES,
)
async def update_workspace_member(
    workspace_id: int,
    user_id: int,
    data: WorkspaceMemberUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceMember:
    try:
        return await WorkspaceService(session).update_member_role(
            workspace_id=workspace_id,
            member_user_id=user_id,
            actor_id=current_user.id,
            data=data,
        )
    except (
        WorkspaceNotFoundError,
        WorkspaceAccessDeniedError,
        WorkspaceMemberNotFoundError,
        WorkspaceOwnerProtectedError,
    ) as exc:
        raise workspace_http_exception(exc) from exc


@router.delete(
    "/{workspace_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def remove_workspace_member(
    workspace_id: int,
    user_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await WorkspaceService(session).remove_member(
            workspace_id=workspace_id,
            member_user_id=user_id,
            actor_id=current_user.id,
        )
    except (
        WorkspaceNotFoundError,
        WorkspaceAccessDeniedError,
        WorkspaceMemberNotFoundError,
        WorkspaceOwnerProtectedError,
    ) as exc:
        raise workspace_http_exception(exc) from exc
