from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectStatus
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Project, session)

    async def create(
        self,
        *,
        workspace_id: int,
        name: str,
        description: str | None,
    ) -> Project:
        project = Project(
            workspace_id=workspace_id,
            name=name,
            description=description,
            status=ProjectStatus.ACTIVE,
        )
        return await self.add(project)

    async def list_by_workspace(self, workspace_id: int) -> list[Project]:
        statement = (
            select(Project)
            .where(Project.workspace_id == workspace_id)
            .order_by(Project.created_at.desc())
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def delete_project(self, project: Project) -> None:
        await self.session.delete(project)
        await self.session.flush()
