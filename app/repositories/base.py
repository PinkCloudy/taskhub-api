from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(
        self,
        model: type[ModelType],
        session: AsyncSession,
    ) -> None:
        self.model = model
        self.session = session

    async def get_by_id(
        self,
        object_id: int,
    ) -> ModelType | None:
        return await self.session.get(self.model, object_id)

    async def add(
        self,
        instance: ModelType,
    ) -> ModelType:
        self.session.add(instance)
        await self.session.flush()
        return instance
