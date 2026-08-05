from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.responses import MUTATION_RESPONSES, RESOURCE_RESPONSES
from app.db.session import get_db_session
from app.models.label import Label, TaskLabel
from app.models.user import User
from app.schemas.label import (
    LabelCreate,
    LabelResponse,
    LabelUpdate,
    TaskLabelResponse,
)
from app.services.label import (
    LabelAlreadyExistsError,
    LabelNotFoundError,
    LabelProjectMismatchError,
    LabelService,
    TaskLabelAlreadyAttachedError,
    TaskLabelNotFoundError,
)
from app.services.task import ArchivedProjectError, TaskNotFoundError
from app.services.workspace import WorkspaceAccessDeniedError

router = APIRouter(tags=["Labels"])


def label_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, (LabelNotFoundError, TaskNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Task or label not found")
    if isinstance(exc, LabelAlreadyExistsError):
        return HTTPException(status.HTTP_409_CONFLICT, "Label name already exists")
    if isinstance(exc, LabelProjectMismatchError):
        return HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Task and label must belong to the same project",
        )
    if isinstance(exc, TaskLabelAlreadyAttachedError):
        return HTTPException(status.HTTP_409_CONFLICT, "Label already attached")
    if isinstance(exc, TaskLabelNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Task label not found")
    if isinstance(exc, ArchivedProjectError):
        return HTTPException(
            status.HTTP_409_CONFLICT,
            "Archived projects cannot be modified",
        )
    return HTTPException(status.HTTP_403_FORBIDDEN, "Workspace access denied")


LABEL_ERRORS = (
    LabelNotFoundError,
    LabelAlreadyExistsError,
    ArchivedProjectError,
    WorkspaceAccessDeniedError,
)


@router.post(
    "/projects/{project_id}/labels",
    response_model=LabelResponse,
    status_code=status.HTTP_201_CREATED,
    responses=MUTATION_RESPONSES,
)
async def create_label(
    project_id: int,
    data: LabelCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Label:
    try:
        return await LabelService(session).create_label(
            project_id=project_id,
            user_id=current_user.id,
            data=data,
        )
    except LABEL_ERRORS as exc:
        raise label_http_exception(exc) from exc


@router.get(
    "/projects/{project_id}/labels",
    response_model=list[LabelResponse],
    responses=RESOURCE_RESPONSES,
)
async def list_labels(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[Label]:
    try:
        return await LabelService(session).list_labels(
            project_id=project_id,
            user_id=current_user.id,
        )
    except (LabelNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise label_http_exception(exc) from exc


@router.patch(
    "/labels/{label_id}",
    response_model=LabelResponse,
    responses=MUTATION_RESPONSES,
)
async def update_label(
    label_id: int,
    data: LabelUpdate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Label:
    try:
        return await LabelService(session).update_label(
            label_id=label_id,
            user_id=current_user.id,
            data=data,
        )
    except LABEL_ERRORS as exc:
        raise label_http_exception(exc) from exc


@router.delete(
    "/labels/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def delete_label(
    label_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await LabelService(session).delete_label(
            label_id=label_id,
            user_id=current_user.id,
        )
    except LABEL_ERRORS as exc:
        raise label_http_exception(exc) from exc


@router.post(
    "/tasks/{task_id}/labels/{label_id}",
    response_model=TaskLabelResponse,
    status_code=status.HTTP_201_CREATED,
    responses=MUTATION_RESPONSES,
)
async def attach_label(
    task_id: int,
    label_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> TaskLabel:
    try:
        return await LabelService(session).attach_label(
            task_id=task_id,
            label_id=label_id,
            user_id=current_user.id,
        )
    except (
        LabelNotFoundError,
        TaskNotFoundError,
        LabelProjectMismatchError,
        TaskLabelAlreadyAttachedError,
        ArchivedProjectError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise label_http_exception(exc) from exc


@router.delete(
    "/tasks/{task_id}/labels/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def detach_label(
    task_id: int,
    label_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await LabelService(session).detach_label(
            task_id=task_id,
            label_id=label_id,
            user_id=current_user.id,
        )
    except (
        LabelNotFoundError,
        TaskNotFoundError,
        LabelProjectMismatchError,
        TaskLabelNotFoundError,
        ArchivedProjectError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise label_http_exception(exc) from exc
