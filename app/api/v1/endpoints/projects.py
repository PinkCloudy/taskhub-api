from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db_session
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.project import ProjectNotFoundError, ProjectService
from app.services.workspace import (
    WorkspaceAccessDeniedError,
    WorkspaceNotFoundError,
)

router = APIRouter(tags=["Projects"])


def project_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, (ProjectNotFoundError, WorkspaceNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Resource not found")
    return HTTPException(status.HTTP_403_FORBIDDEN, "Workspace access denied")


@router.post(
    "/workspaces/{workspace_id}/projects",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    workspace_id: int,
    data: ProjectCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    try:
        return await ProjectService(session).create_project(
            workspace_id=workspace_id,
            user_id=current_user.id,
            data=data,
        )
    except (WorkspaceNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise project_http_exception(exc) from exc


@router.get(
    "/workspaces/{workspace_id}/projects",
    response_model=list[ProjectResponse],
)
async def list_projects(
    workspace_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[Project]:
    try:
        return await ProjectService(session).list_projects(
            workspace_id=workspace_id,
            user_id=current_user.id,
        )
    except (WorkspaceNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise project_http_exception(exc) from exc


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    try:
        return await ProjectService(session).get_project(
            project_id=project_id,
            user_id=current_user.id,
        )
    except (ProjectNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise project_http_exception(exc) from exc


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    try:
        return await ProjectService(session).update_project(
            project_id=project_id,
            user_id=current_user.id,
            data=data,
        )
    except (ProjectNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise project_http_exception(exc) from exc


@router.post(
    "/projects/{project_id}/archive",
    response_model=ProjectResponse,
)
async def archive_project(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    try:
        return await ProjectService(session).archive_project(
            project_id=project_id,
            user_id=current_user.id,
        )
    except (ProjectNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise project_http_exception(exc) from exc
