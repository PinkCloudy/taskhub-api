from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.responses import MUTATION_RESPONSES, RESOURCE_RESPONSES
from app.db.session import get_db_session
from app.models.comment import Comment
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse
from app.services.comment import CommentNotFoundError, CommentService
from app.services.task import TaskNotFoundError
from app.services.workspace import WorkspaceAccessDeniedError

router = APIRouter(tags=["Comments"])


def comment_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, (CommentNotFoundError, TaskNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Task or comment not found")
    return HTTPException(status.HTTP_403_FORBIDDEN, "Workspace access denied")


@router.post(
    "/tasks/{task_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    responses=MUTATION_RESPONSES,
)
async def create_comment(
    task_id: int,
    data: CommentCreate,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Comment:
    try:
        return await CommentService(session).create_comment(
            task_id=task_id,
            author_id=current_user.id,
            data=data,
        )
    except (TaskNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise comment_http_exception(exc) from exc


@router.get(
    "/tasks/{task_id}/comments",
    response_model=list[CommentResponse],
    responses=RESOURCE_RESPONSES,
)
async def list_comments(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[Comment]:
    try:
        return await CommentService(session).list_comments(
            task_id=task_id,
            user_id=current_user.id,
        )
    except (TaskNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise comment_http_exception(exc) from exc


@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def delete_comment(
    comment_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await CommentService(session).delete_comment(
            comment_id=comment_id,
            user_id=current_user.id,
        )
    except (
        CommentNotFoundError,
        TaskNotFoundError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise comment_http_exception(exc) from exc
