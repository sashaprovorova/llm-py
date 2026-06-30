from collections.abc import AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.errors import UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import AsyncSessionLocal
from app.repositories.chat_messages import ChatMessagesRepository
from app.repositories.users import UsersRepository
from app.services.openrouter_client import OpenRouterClient
from app.usecases.auth import AuthUseCase
from app.usecases.chat import ChatUseCase

# настройка Bearer token авторизации для Swagger
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# сессия бд для запроса и закрывает её после выполнения endpoint
async def get_session() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session

# отдельный клиент, чтобы usecase не работал с httpx напрямую
def get_openrouter_client() -> OpenRouterClient:
    return OpenRouterClient()

# передаём текущую сессию бд в слой доступа к таблице users
def get_users_repository(
    session: AsyncSession = Depends(get_session),
) -> UsersRepository:
    return UsersRepository(session)

# передаём текущую сессию бд в слой доступа к таблице chat_messages
def get_chat_messages_repository(
    session: AsyncSession = Depends(get_session),
) -> ChatMessagesRepository:
    return ChatMessagesRepository(session)

# собираем бизнес логику авторизации из нужного ей репозитория
def get_auth_usecase(
    users_repository: UsersRepository = Depends(get_users_repository),
) -> AuthUseCase:
    return AuthUseCase(users_repository)

# собираем бизнес логику чата из репозитория истории и клиента OpenRouter
def get_chat_usecase(
    messages_repository: ChatMessagesRepository = Depends(get_chat_messages_repository),
    openrouter_client: OpenRouterClient = Depends(get_openrouter_client),
) -> ChatUseCase:
    return ChatUseCase(messages_repository, openrouter_client)

# проверяем jwt и достаёт user_id, чтобы endpoint работал от имени текущего пользователя
def get_current_user_id(token: str = Depends(oauth2_scheme)) -> int:
    try:
        payload = decode_access_token(token)
        return int(payload["sub"])
    except (UnauthorizedError, KeyError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error