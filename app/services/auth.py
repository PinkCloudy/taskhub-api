from datetime import UTC, datetime

from jwt.exceptions import InvalidTokenError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import RegisterRequest


class EmailAlreadyExistsError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repository = UserRepository(session)
        self.refresh_token_repository = RefreshTokenRepository(session)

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

    async def issue_tokens(self, user: User) -> tuple[str, str]:
        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        payload = decode_token(refresh_token)

        jti = payload.get("jti")
        expires_at_timestamp = payload.get("exp")

        if not isinstance(jti, str) or not isinstance(expires_at_timestamp, int):
            raise InvalidRefreshTokenError

        await self.refresh_token_repository.create(
            user_id=user.id,
            jti=jti,
            expires_at=datetime.fromtimestamp(expires_at_timestamp, UTC),
        )
        await self.session.commit()

        return access_token, refresh_token

    async def refresh_access_token(self, token: str) -> str:
        user_id, jti = self._decode_refresh_token(token)
        stored_token = await self.refresh_token_repository.get_active_by_jti(jti)

        if stored_token is None or stored_token.user_id != user_id:
            raise InvalidRefreshTokenError

        user = await self.user_repository.get_by_id(user_id)
        if user is None or not user.is_active:
            raise InvalidRefreshTokenError

        return create_access_token(subject=str(user.id))

    async def revoke_refresh_token(self, token: str) -> None:
        user_id, jti = self._decode_refresh_token(token)
        stored_token = await self.refresh_token_repository.get_active_by_jti(jti)

        if stored_token is None or stored_token.user_id != user_id:
            raise InvalidRefreshTokenError

        await self.refresh_token_repository.revoke(stored_token)
        await self.session.commit()

    @staticmethod
    def _decode_refresh_token(token: str) -> tuple[int, str]:
        try:
            payload = decode_token(token)
            if payload.get("type") != "refresh":
                raise InvalidRefreshTokenError

            subject = payload.get("sub")
            jti = payload.get("jti")

            if not isinstance(subject, str) or not isinstance(jti, str):
                raise InvalidRefreshTokenError

            return int(subject), jti
        except (InvalidTokenError, ValueError) as exc:
            raise InvalidRefreshTokenError from exc
