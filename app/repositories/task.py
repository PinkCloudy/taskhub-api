from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Task, session)

    async def create(
        self,
        *,
        project_id: int,
        created_by: int,
        title: str,
        description: str | None,
        assignee_id: int | None,
        status: TaskStatus,
        priority: TaskPriority,
        due_date: datetime | None,
    ) -> Task:
        task = Task(
            project_id=project_id,
            created_by=created_by,
            title=title,
            description=description,
            assignee_id=assignee_id,
            status=status,
            priority=priority,
            due_date=due_date,
        )
        return await self.add(task)

    async def list_filtered(
        self,
        *,
        project_id: int,
        status: TaskStatus | None,
        priority: TaskPriority | None,
        assignee_id: int | None,
        page: int,
        limit: int,
    ) -> tuple[list[Task], int]:
        filters = [Task.project_id == project_id]
        if status is not None:
            filters.append(Task.status == status)
        if priority is not None:
            filters.append(Task.priority == priority)
        if assignee_id is not None:
            filters.append(Task.assignee_id == assignee_id)

        count_statement = select(func.count()).select_from(Task).where(*filters)
        total = int((await self.session.execute(count_statement)).scalar_one())

        statement = (
            select(Task)
            .where(*filters)
            .order_by(Task.created_at.desc(), Task.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all()), total

    async def delete_task(self, task: Task) -> None:
        await self.session.delete(task)
        await self.session.flush()
