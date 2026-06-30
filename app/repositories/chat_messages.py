from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ChatMessage

class ChatMessagesRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    # сохраняем одно сообщение пользователя или ассистента в бд
    async def add_message( self, user_id: int, role: str, content: str,
    ) -> ChatMessage:
        message = ChatMessage( user_id=user_id, role=role, content=content)

        self._session.add(message)
        await self._session.commit()
        await self._session.refresh(message)

        return message

    # берем последние n сообщений пользователя для контекста llm
    async def get_last_messages( self, user_id: int, limit: int,
    ) -> list[ChatMessage]:
        result = await self._session.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )

        messages = list(result.scalars().all())
        return list(reversed(messages))

    # возвращаем всю историю пользователя в обычном порядке: от старых к новым
    async def get_all_messages(self, user_id: int) -> list[ChatMessage]:
        result = await self._session.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user_id)
            .order_by(ChatMessage.created_at.asc())
        )

        return list(result.scalars().all())

    # удаляем всю историю сообщений только для конкретного пользователя
    async def delete_all_messages(self, user_id: int) -> None:
        await self._session.execute(
            delete(ChatMessage).where(ChatMessage.user_id == user_id)
        )
        await self._session.commit()