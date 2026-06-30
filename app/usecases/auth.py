from app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.repositories.users import UsersRepository


class AuthUseCase:
    def __init__(self, users_repository: UsersRepository):
        self._users_repository = users_repository

    # регистрирует пользователя: проверяет email, хеширует пароль и сохраняет в бд
    async def register(self, email: str, password: str) -> User:
        existing_user = await self._users_repository.get_by_email(email)

        if existing_user is not None:
            raise ConflictError("User with this email already exists")

        password_hash = hash_password(password)

        return await self._users_repository.create(
            email=email,
            password_hash=password_hash,
        )

    # проверяет email и пароль, затем создаёт jwt токен для пользователя
    async def login(self, email: str, password: str) -> str:
        user = await self._users_repository.get_by_email(email)

        if user is None:
            raise UnauthorizedError("Invalid email or password")

        if not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        return create_access_token(
            user_id=user.id,
            role=user.role,
        )

    # возвращает профиль пользователя по id из jwt
    async def get_profile(self, user_id: int) -> User:
        user = await self._users_repository.get_by_id(user_id)

        if user is None:
            raise NotFoundError("User not found")

        return user