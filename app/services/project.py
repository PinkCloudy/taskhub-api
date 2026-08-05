from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectStatus
from app.models.workspace import WorkspaceRole
from app.repositories.project import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.workspace import WorkspaceService


class ProjectNotFoundError(Exception):
    pass


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.project_repository = ProjectRepository(session)
        self.workspace_service = WorkspaceService(session)

    async def create_project(
        self,
        *,
        workspace_id: int,
        user_id: int,
        data: ProjectCreate,
    ) -> Project:
        await self.workspace_service.get_workspace(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        await self.workspace_service.require_roles(
            workspace_id=workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
        )
        project = await self.project_repository.create(
            workspace_id=workspace_id,
            name=data.name,
            description=data.description,
        )
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def list_projects(
        self,
        *,
        workspace_id: int,
        user_id: int,
    ) -> list[Project]:
        await self.workspace_service.get_workspace(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return await self.project_repository.list_by_workspace(workspace_id)

    async def get_project(self, *, project_id: int, user_id: int) -> Project:
        project = await self._get_project(project_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=user_id,
        )
        return project

    async def update_project(
        self,
        *,
        project_id: int,
        user_id: int,
        data: ProjectUpdate,
    ) -> Project:
        project = await self._get_project(project_id)
        await self.workspace_service.require_roles(
            workspace_id=project.workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
        )

        changes = data.model_dump(exclude_unset=True)
        for field, value in changes.items():
            setattr(project, field, value)

        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def archive_project(self, *, project_id: int, user_id: int) -> Project:
        project = await self._get_project(project_id)
        await self.workspace_service.require_roles(
            workspace_id=project.workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
        )
        project.status = ProjectStatus.ARCHIVED
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def delete_project(self, *, project_id: int, user_id: int) -> None:
        project = await self._get_project(project_id)
        await self.workspace_service.require_roles(
            workspace_id=project.workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER},
        )
        await self.project_repository.delete_project(project)
        await self.session.commit()

    async def _get_project(self, project_id: int) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if project is None:
            raise ProjectNotFoundError
        return project
