from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.responses import MUTATION_RESPONSES, RESOURCE_RESPONSES
from app.db.session import get_db_session
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate
from app.services.notification import send_task_assignment_email
from app.services.task import (
    ArchivedProjectError,
    TaskAssigneeNotMemberError,
    TaskNotFoundError,
    TaskService,
)
from app.services.workspace import WorkspaceAccessDeniedError

router = APIRouter(tags=["Tasks"])


async def schedule_assignment_notification(
    *,
    task: Task,
    session: AsyncSession,
    background_tasks: BackgroundTasks,
) -> None:
    if task.assignee_id is None:
        return
    assignee = await UserRepository(session).get_by_id(task.assignee_id)
    if assignee is None:
        return
    background_tasks.add_task(
        send_task_assignment_email,
        recipient=assignee.email,
        task_title=task.title,
    )


def task_http_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, TaskNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Task or project not found")
    if isinstance(exc, TaskAssigneeNotMemberError):
        return HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Assignee must be a workspace member",
        )
    if isinstance(exc, ArchivedProjectError):
        return HTTPException(
            status.HTTP_409_CONFLICT,
            "Archived projects cannot be modified",
        )
    return HTTPException(status.HTTP_403_FORBIDDEN, "Workspace access denied")


@router.post(
    "/projects/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    responses=MUTATION_RESPONSES,
)
async def create_task(
    project_id: int,
    data: TaskCreate,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    try:
        task = await TaskService(session).create_task(
            project_id=project_id,
            user_id=current_user.id,
            data=data,
        )
        await schedule_assignment_notification(
            task=task,
            session=session,
            background_tasks=background_tasks,
        )
        return task
    except (
        TaskNotFoundError,
        TaskAssigneeNotMemberError,
        ArchivedProjectError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise task_http_exception(exc) from exc


@router.get(
    "/projects/{project_id}/tasks",
    response_model=TaskListResponse,
    responses=RESOURCE_RESPONSES,
)
async def list_tasks(
    project_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    task_status: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: Annotated[TaskPriority | None, Query()] = None,
    assignee_id: Annotated[int | None, Query(ge=1)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> TaskListResponse:
    try:
        return await TaskService(session).list_tasks(
            project_id=project_id,
            user_id=current_user.id,
            status=task_status,
            priority=priority,
            assignee_id=assignee_id,
            page=page,
            limit=limit,
        )
    except (TaskNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise task_http_exception(exc) from exc


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    responses=RESOURCE_RESPONSES,
)
async def get_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    try:
        return await TaskService(session).get_task(
            task_id=task_id,
            user_id=current_user.id,
        )
    except (TaskNotFoundError, WorkspaceAccessDeniedError) as exc:
        raise task_http_exception(exc) from exc


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    responses=MUTATION_RESPONSES,
)
async def update_task(
    task_id: int,
    data: TaskUpdate,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Task:
    try:
        task = await TaskService(session).update_task(
            task_id=task_id,
            user_id=current_user.id,
            data=data,
        )
        if "assignee_id" in data.model_fields_set:
            await schedule_assignment_notification(
                task=task,
                session=session,
                background_tasks=background_tasks,
            )
        return task
    except (
        TaskNotFoundError,
        TaskAssigneeNotMemberError,
        ArchivedProjectError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise task_http_exception(exc) from exc


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MUTATION_RESPONSES,
)
async def delete_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    try:
        await TaskService(session).delete_task(
            task_id=task_id,
            user_id=current_user.id,
        )
    except (
        TaskNotFoundError,
        ArchivedProjectError,
        WorkspaceAccessDeniedError,
    ) as exc:
        raise task_http_exception(exc) from exc
