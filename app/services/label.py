from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.label import Label, TaskLabel
from app.models.project import Project, ProjectStatus
from app.models.task import Task
from app.models.workspace import WorkspaceRole
from app.repositories.label import LabelRepository
from app.repositories.project import ProjectRepository
from app.repositories.task import TaskRepository
from app.schemas.label import LabelCreate, LabelUpdate
from app.services.task import ArchivedProjectError, TaskNotFoundError
from app.services.workspace import WorkspaceService


class LabelNotFoundError(Exception):
    pass


class LabelAlreadyExistsError(Exception):
    pass


class LabelProjectMismatchError(Exception):
    pass


class TaskLabelAlreadyAttachedError(Exception):
    pass


class TaskLabelNotFoundError(Exception):
    pass


class LabelService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.label_repository = LabelRepository(session)
        self.project_repository = ProjectRepository(session)
        self.task_repository = TaskRepository(session)
        self.workspace_service = WorkspaceService(session)

    async def create_label(
        self,
        *,
        project_id: int,
        user_id: int,
        data: LabelCreate,
    ) -> Label:
        project = await self._get_project(project_id)
        await self._require_write_access(project, user_id)
        existing = await self.label_repository.get_by_project_and_name(
            project_id=project_id,
            name=data.name,
        )
        if existing is not None:
            raise LabelAlreadyExistsError

        try:
            label = await self.label_repository.create(
                project_id=project_id,
                name=data.name,
                color=data.color,
            )
            await self.session.commit()
            await self.session.refresh(label)
            return label
        except IntegrityError as exc:
            await self.session.rollback()
            raise LabelAlreadyExistsError from exc

    async def list_labels(self, *, project_id: int, user_id: int) -> list[Label]:
        project = await self._get_project(project_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=user_id,
        )
        return await self.label_repository.list_by_project(project_id)

    async def update_label(
        self,
        *,
        label_id: int,
        user_id: int,
        data: LabelUpdate,
    ) -> Label:
        label = await self._get_label(label_id)
        project = await self._get_project(label.project_id)
        await self._require_write_access(project, user_id)

        changes = data.model_dump(exclude_unset=True)
        if "name" in changes:
            existing = await self.label_repository.get_by_project_and_name(
                project_id=label.project_id,
                name=changes["name"],
            )
            if existing is not None and existing.id != label.id:
                raise LabelAlreadyExistsError

        for field, value in changes.items():
            setattr(label, field, value.upper() if field == "color" else value)

        try:
            await self.session.commit()
            await self.session.refresh(label)
            return label
        except IntegrityError as exc:
            await self.session.rollback()
            raise LabelAlreadyExistsError from exc

    async def delete_label(self, *, label_id: int, user_id: int) -> None:
        label = await self._get_label(label_id)
        project = await self._get_project(label.project_id)
        await self._require_write_access(project, user_id)
        await self.label_repository.delete_label(label)
        await self.session.commit()

    async def attach_label(
        self,
        *,
        task_id: int,
        label_id: int,
        user_id: int,
    ) -> TaskLabel:
        task, label, project = await self._get_task_label_project(task_id, label_id)
        await self._require_write_access(project, user_id)
        if label.project_id != task.project_id:
            raise LabelProjectMismatchError
        existing = await self.label_repository.get_task_label(
            task_id=task_id,
            label_id=label_id,
        )
        if existing is not None:
            raise TaskLabelAlreadyAttachedError
        task_label = await self.label_repository.attach_to_task(
            task_id=task_id,
            label_id=label_id,
        )
        await self.session.commit()
        return task_label

    async def detach_label(
        self,
        *,
        task_id: int,
        label_id: int,
        user_id: int,
    ) -> None:
        task, label, project = await self._get_task_label_project(task_id, label_id)
        await self._require_write_access(project, user_id)
        if label.project_id != task.project_id:
            raise LabelProjectMismatchError
        task_label = await self.label_repository.get_task_label(
            task_id=task_id,
            label_id=label_id,
        )
        if task_label is None:
            raise TaskLabelNotFoundError
        await self.label_repository.detach_from_task(task_label)
        await self.session.commit()

    async def _get_task_label_project(
        self,
        task_id: int,
        label_id: int,
    ) -> tuple[Task, Label, Project]:
        task = await self.task_repository.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError
        label = await self._get_label(label_id)
        project = await self._get_project(task.project_id)
        return task, label, project

    async def _get_label(self, label_id: int) -> Label:
        label = await self.label_repository.get_by_id(label_id)
        if label is None:
            raise LabelNotFoundError
        return label

    async def _get_project(self, project_id: int) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if project is None:
            raise LabelNotFoundError
        return project

    async def _require_write_access(self, project: Project, user_id: int) -> None:
        if project.status is ProjectStatus.ARCHIVED:
            raise ArchivedProjectError
        await self.workspace_service.require_roles(
            workspace_id=project.workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
        )
