from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import UserRole
from app.models.workspace import (
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)
from app.repositories.user import UserRepository
from app.repositories.workspace import WorkspaceRepository
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceMemberCreate,
    WorkspaceMemberUpdate,
    WorkspaceUpdate,
)


class WorkspaceNotFoundError(Exception):
    pass


class WorkspaceAccessDeniedError(Exception):
    pass


class WorkspaceUserNotFoundError(Exception):
    pass


class WorkspaceMemberAlreadyExistsError(Exception):
    pass


class WorkspaceMemberNotFoundError(Exception):
    pass


class WorkspaceOwnerProtectedError(Exception):
    pass


class WorkspaceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workspace_repository = WorkspaceRepository(session)
        self.user_repository = UserRepository(session)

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
        workspace = await self._get_workspace(workspace_id)
        await self.require_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return workspace

    async def update_workspace(
        self,
        *,
        workspace_id: int,
        user_id: int,
        data: WorkspaceUpdate,
    ) -> Workspace:
        workspace = await self._get_workspace(workspace_id)
        await self.require_roles(
            workspace_id=workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER},
        )
        workspace.name = data.name
        await self.session.commit()
        await self.session.refresh(workspace)
        return workspace

    async def delete_workspace(self, *, workspace_id: int, user_id: int) -> None:
        workspace = await self._get_workspace(workspace_id)
        await self.require_roles(
            workspace_id=workspace_id,
            user_id=user_id,
            allowed_roles={WorkspaceRole.OWNER},
        )
        await self.workspace_repository.delete_workspace(workspace)
        await self.session.commit()

    async def add_member(
        self,
        *,
        workspace_id: int,
        actor_id: int,
        data: WorkspaceMemberCreate,
    ) -> WorkspaceMember:
        await self._get_workspace(workspace_id)
        await self.require_roles(
            workspace_id=workspace_id,
            user_id=actor_id,
            allowed_roles={WorkspaceRole.OWNER},
        )

        user = await self.user_repository.get_by_email(str(data.email).lower())
        if user is None:
            raise WorkspaceUserNotFoundError

        existing_member = await self.workspace_repository.get_membership(
            workspace_id=workspace_id,
            user_id=user.id,
        )
        if existing_member is not None:
            raise WorkspaceMemberAlreadyExistsError

        member = await self.workspace_repository.add_member(
            workspace_id=workspace_id,
            user_id=user.id,
            role=data.role,
        )
        await self.session.commit()
        return member

    async def update_member_role(
        self,
        *,
        workspace_id: int,
        member_user_id: int,
        actor_id: int,
        data: WorkspaceMemberUpdate,
    ) -> WorkspaceMember:
        workspace = await self._get_workspace(workspace_id)
        await self.require_roles(
            workspace_id=workspace_id,
            user_id=actor_id,
            allowed_roles={WorkspaceRole.OWNER},
        )
        if member_user_id == workspace.owner_id:
            raise WorkspaceOwnerProtectedError

        member = await self.workspace_repository.get_membership(
            workspace_id=workspace_id,
            user_id=member_user_id,
        )
        if member is None:
            raise WorkspaceMemberNotFoundError

        member.role = data.role
        await self.session.commit()
        return member

    async def remove_member(
        self,
        *,
        workspace_id: int,
        member_user_id: int,
        actor_id: int,
    ) -> None:
        workspace = await self._get_workspace(workspace_id)
        await self.require_roles(
            workspace_id=workspace_id,
            user_id=actor_id,
            allowed_roles={WorkspaceRole.OWNER},
        )
        if member_user_id == workspace.owner_id:
            raise WorkspaceOwnerProtectedError

        member = await self.workspace_repository.get_membership(
            workspace_id=workspace_id,
            user_id=member_user_id,
        )
        if member is None:
            raise WorkspaceMemberNotFoundError

        await self.workspace_repository.remove_member(member)
        await self.session.commit()

    async def require_membership(
        self,
        *,
        workspace_id: int,
        user_id: int,
    ) -> WorkspaceMember | None:
        if await self._is_admin(user_id):
            return None

        member = await self.workspace_repository.get_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        if member is None:
            raise WorkspaceAccessDeniedError
        return member

    async def require_roles(
        self,
        *,
        workspace_id: int,
        user_id: int,
        allowed_roles: set[WorkspaceRole],
    ) -> WorkspaceMember | None:
        if await self._is_admin(user_id):
            return None

        member = await self.require_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        if member is None or member.role not in allowed_roles:
            raise WorkspaceAccessDeniedError
        return member

    async def _is_admin(self, user_id: int) -> bool:
        user = await self.user_repository.get_by_id(user_id)
        return user is not None and user.role is UserRole.ADMIN

    async def _get_workspace(self, workspace_id: int) -> Workspace:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if workspace is None:
            raise WorkspaceNotFoundError
        return workspace
