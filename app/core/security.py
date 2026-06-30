from datetime import datetime, timedelta, timezone
from typing import Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings
from app.core.errors import UnauthorizedError

# настраиваем bcrypt для безопасного хеширования паролей
password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# превращает обычный пароль в хеш перед сохранением в бд
def hash_password(password: str) -> str:
    return password_context.hash(password)

# сравнивает введённый пароль с хешем из базы при логине
def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)

# создаёт jwt токен с id пользователя, ролью и временем истечения
def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": expires_at,
    }

    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)

# проверяет jwt токен и возвращает его данные

# если токен неверный или истёк, выбрасываем доменную ошибку авторизации
def decode_access_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg])
    except JWTError as error:
        raise UnauthorizedError("Invalid or expired token") from error