from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import ChangePasswordRequest, UserUpdate


class IncorrectPasswordError(Exception):
    pass


class SamePasswordError(Exception):
    pass


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def update_profile(self, user: User, data: UserUpdate) -> User:
        user.full_name = data.full_name
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def change_password(
        self,
        user: User,
        data: ChangePasswordRequest,
    ) -> None:
        if not verify_password(data.current_password, user.hashed_password):
            raise IncorrectPasswordError

        if verify_password(data.new_password, user.hashed_password):
            raise SamePasswordError

        user.hashed_password = hash_password(data.new_password)
        await self.session.commit()
