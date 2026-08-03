from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workspace import Workspace, WorkspaceRole
from app.repositories.workspace import WorkspaceRepository
from app.schemas.workspace import WorkspaceCreate


class WorkspaceNotFoundError(Exception):
    pass


class WorkspaceAccessDeniedError(Exception):
    pass


class WorkspaceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workspace_repository = WorkspaceRepository(
            session,
        )

    async def create_workspace(
        self,
        *,
        data: WorkspaceCreate,
        owner_id: int,
    ) -> Workspace:
        workspace = await self.workspace_repository.create(
            name=data.name,
            owner_id=owner_id,
        )

        await self.workspace_repository.add_member(
            workspace_id=workspace.id,
            user_id=owner_id,
            role=WorkspaceRole.OWNER,
        )

        await self.session.commit()
        await self.session.refresh(workspace)

        return workspace

    async def get_workspace(
        self,
        *,
        workspace_id: int,
        user_id: int,
    ) -> Workspace:
        workspace = await self.workspace_repository.get_by_id(
            workspace_id,
        )

        if workspace is None:
            raise WorkspaceNotFoundError

        membership = await self.workspace_repository.get_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )

        if membership is None:
            raise WorkspaceAccessDeniedError

        return workspace
