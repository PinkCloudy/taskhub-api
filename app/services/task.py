from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import TaskCache
from app.models.project import Project, ProjectStatus
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.workspace import WorkspaceRole
from app.repositories.project import ProjectRepository
from app.repositories.task import TaskRepository
from app.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate
from app.services.workspace import (
    WorkspaceAccessDeniedError,
    WorkspaceService,
)


class TaskNotFoundError(Exception):
    pass


class TaskAssigneeNotMemberError(Exception):
    pass


class ArchivedProjectError(Exception):
    pass


class TaskService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.task_repository = TaskRepository(session)
        self.project_repository = ProjectRepository(session)
        self.workspace_service = WorkspaceService(session)
        self.task_cache = TaskCache()

    async def create_task(
        self,
        *,
        project_id: int,
        user_id: int,
        data: TaskCreate,
    ) -> Task:
        project = await self._get_project(project_id)
        await self._require_write_access(project, user_id)
        await self._validate_assignee(project, data.assignee_id)

        task = await self.task_repository.create(
            project_id=project_id,
            created_by=user_id,
            title=data.title,
            description=data.description,
            assignee_id=data.assignee_id,
            status=data.status,
            priority=data.priority,
            due_date=data.due_date,
        )
        await self.session.commit()
        await self.session.refresh(task)
        await self.task_cache.invalidate_project(project_id)
        return task

    async def list_tasks(
        self,
        *,
        project_id: int,
        user_id: int,
        status: TaskStatus | None,
        priority: TaskPriority | None,
        assignee_id: int | None,
        page: int,
        limit: int,
    ) -> TaskListResponse:
        project = await self._get_project(project_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=user_id,
        )

        cache_key = self.task_cache.build_list_key(
            project_id=project_id,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            page=page,
            limit=limit,
        )
        cached_response = await self.task_cache.get(cache_key)
        if cached_response is not None:
            return TaskListResponse.model_validate_json(cached_response)

        tasks, total = await self.task_repository.list_filtered(
            project_id=project_id,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            page=page,
            limit=limit,
        )
        response = TaskListResponse(
            items=[TaskResponse.model_validate(task) for task in tasks],
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit,
        )
        await self.task_cache.set(cache_key, response.model_dump_json())
        return response

    async def get_task(self, *, task_id: int, user_id: int) -> Task:
        task = await self._get_task(task_id)
        project = await self._get_project(task.project_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=user_id,
        )
        return task

    async def update_task(
        self,
        *,
        task_id: int,
        user_id: int,
        data: TaskUpdate,
    ) -> Task:
        task = await self._get_task(task_id)
        project = await self._get_project(task.project_id)
        await self._require_write_access(project, user_id)

        changes = data.model_dump(exclude_unset=True)
        if "assignee_id" in changes:
            await self._validate_assignee(project, changes["assignee_id"])

        for field, value in changes.items():
            setattr(task, field, value)

        await self.session.commit()
        await self.session.refresh(task)
        await self.task_cache.invalidate_project(task.project_id)
        return task

    async def delete_task(self, *, task_id: int, user_id: int) -> None:
        task = await self._get_task(task_id)
        project = await self._get_project(task.project_id)
        await self._require_write_access(project, user_id)
        await self.task_repository.delete_task(task)
        await self.session.commit()
        await self.task_cache.invalidate_project(task.project_id)

    async def _get_task(self, task_id: int) -> Task:
        task = await self.task_repository.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError
        return task

    async def _get_project(self, project_id: int) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if project is None:
            raise TaskNotFoundError
        return project

    async def _require_write_access(self, project: Project, user_id: int) -> None:
        if project.status is ProjectStatus.ARCHIVED:
            raise ArchivedProjectError
        await self.workspace_service.require_roles(
            workspace_id=project.workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
        )

    async def _validate_assignee(
        self,
        project: Project,
        assignee_id: int | None,
    ) -> None:
        if assignee_id is None:
            return
        try:
            await self.workspace_service.require_membership(
                workspace_id=project.workspace_id,
                user_id=assignee_id,
            )
        except WorkspaceAccessDeniedError as exc:
            raise TaskAssigneeNotMemberError from exc
