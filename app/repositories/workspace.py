from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workspace import (
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)
from app.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Workspace, session)

    async def create(
        self,
        *,
        name: str,
        owner_id: int,
    ) -> Workspace:
        workspace = Workspace(
            name=name,
            owner_id=owner_id,
        )

        return await self.add(workspace)

    async def add_member(
        self,
        *,
        workspace_id: int,
        user_id: int,
        role: WorkspaceRole,
    ) -> WorkspaceMember:
        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )

        self.session.add(member)
        await self.session.flush()

        return member

    async def get_membership(
        self,
        *,
        workspace_id: int,
        user_id: int,
    ) -> WorkspaceMember | None:
        statement = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def remove_member(self, member: WorkspaceMember) -> None:
        await self.session.delete(member)
        await self.session.flush()

    async def delete_workspace(self, workspace: Workspace) -> None:
        await self.session.delete(workspace)
        await self.session.flush()
