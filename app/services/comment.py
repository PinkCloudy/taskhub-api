from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.project import Project
from app.models.workspace import WorkspaceRole
from app.repositories.comment import CommentRepository
from app.repositories.project import ProjectRepository
from app.repositories.task import TaskRepository
from app.schemas.comment import CommentCreate
from app.services.task import TaskNotFoundError
from app.services.workspace import WorkspaceService


class CommentNotFoundError(Exception):
    pass


class CommentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.comment_repository = CommentRepository(session)
        self.task_repository = TaskRepository(session)
        self.project_repository = ProjectRepository(session)
        self.workspace_service = WorkspaceService(session)

    async def create_comment(
        self,
        *,
        task_id: int,
        author_id: int,
        data: CommentCreate,
    ) -> Comment:
        project = await self._get_project_for_task(task_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=author_id,
        )
        comment = await self.comment_repository.create(
            task_id=task_id,
            author_id=author_id,
            content=data.content,
        )
        await self.session.commit()
        await self.session.refresh(comment)
        return comment

    async def list_comments(
        self,
        *,
        task_id: int,
        user_id: int,
    ) -> list[Comment]:
        project = await self._get_project_for_task(task_id)
        await self.workspace_service.require_membership(
            workspace_id=project.workspace_id,
            user_id=user_id,
        )
        return await self.comment_repository.list_by_task(task_id)

    async def delete_comment(self, *, comment_id: int, user_id: int) -> None:
        comment = await self.comment_repository.get_by_id(comment_id)
        if comment is None:
            raise CommentNotFoundError
        project = await self._get_project_for_task(comment.task_id)

        if comment.author_id == user_id:
            await self.workspace_service.require_membership(
                workspace_id=project.workspace_id,
                user_id=user_id,
            )
        else:
            await self.workspace_service.require_roles(
                workspace_id=project.workspace_id,
                user_id=user_id,
                allowed_roles={WorkspaceRole.OWNER, WorkspaceRole.EDITOR},
            )

        await self.comment_repository.delete_comment(comment)
        await self.session.commit()

    async def _get_project_for_task(self, task_id: int) -> Project:
        task = await self.task_repository.get_by_id(task_id)
        if task is None:
            raise TaskNotFoundError
        project = await self.project_repository.get_by_id(task.project_id)
        if project is None:
            raise TaskNotFoundError
        return project
