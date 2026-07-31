from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import RegisterRequest


class EmailAlreadyExistsError(Exception):
    pass


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repository = UserRepository(session)

    async def register_user(
        self,
        data: RegisterRequest,
    ) -> User:
        normalized_email = str(data.email).lower()

        existing_user = await self.user_repository.get_by_email(normalized_email)

        if existing_user is not None:
            raise EmailAlreadyExistsError

        try:
            user = await self.user_repository.create(
                email=normalized_email,
                full_name=data.full_name,
                hashed_password=hash_password(data.password),
            )

            await self.session.commit()
            await self.session.refresh(user)

        except IntegrityError as exc:
            await self.session.rollback()
            raise EmailAlreadyExistsError from exc

        return user

    async def authenticate_user(
        self,
        email: str,
        password: str,
    ) -> User | None:
        normalized_email = email.lower()

        user = await self.user_repository.get_by_email(normalized_email)

        if user is None:
            return None

        if not verify_password(
            password,
            user.hashed_password,
        ):
            return None

        return user
