from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.label import Label, TaskLabel
from app.repositories.base import BaseRepository


class LabelRepository(BaseRepository[Label]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Label, session)

    async def create(self, *, project_id: int, name: str, color: str) -> Label:
        return await self.add(
            Label(
                project_id=project_id,
                name=name,
                color=color.upper(),
            )
        )

    async def list_by_project(self, project_id: int) -> list[Label]:
        statement = (
            select(Label)
            .where(Label.project_id == project_id)
            .order_by(Label.name.asc())
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_by_project_and_name(
        self,
        *,
        project_id: int,
        name: str,
    ) -> Label | None:
        statement = select(Label).where(
            Label.project_id == project_id,
            Label.name == name,
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_task_label(
        self,
        *,
        task_id: int,
        label_id: int,
    ) -> TaskLabel | None:
        return await self.session.get(TaskLabel, (task_id, label_id))

    async def attach_to_task(self, *, task_id: int, label_id: int) -> TaskLabel:
        task_label = TaskLabel(task_id=task_id, label_id=label_id)
        self.session.add(task_label)
        await self.session.flush()
        return task_label

    async def detach_from_task(self, task_label: TaskLabel) -> None:
        await self.session.delete(task_label)
        await self.session.flush()

    async def delete_label(self, label: Label) -> None:
        await self.session.delete(label)
        await self.session.flush()
