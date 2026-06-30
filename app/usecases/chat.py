from app.db.models import ChatMessage
from app.repositories.chat_messages import ChatMessagesRepository
from app.services.openrouter_client import OpenRouterClient


class ChatUseCase:
    def __init__(
        self,
        messages_repository: ChatMessagesRepository,
        openrouter_client: OpenRouterClient,
    ):
        self._messages_repository = messages_repository
        self._openrouter_client = openrouter_client

    # собираем контекст, отправляет запрос в llm и сохраняем диалог в историю
    async def ask(
        self,
        user_id: int,
        prompt: str,
        system: str | None,
        max_history: int,
        temperature: float,
    ) -> str:
        messages: list[dict[str, str]] = []

        # если есть system-инструкция, добавляем её первой в контекст модели
        if system:
            messages.append(
                {
                    "role": "system",
                    "content": system,
                }
            )

        # берём последние сообщения пользователя, чтобы модель видела часть истории
        history = await self._messages_repository.get_last_messages(
            user_id=user_id,
            limit=max_history,
        )

        # переводим сохранённую историю в формат messages для OpenRouter
        for message in history:
            messages.append(
                {
                    "role": message.role,
                    "content": message.content,
                }
            )
        # добавляем текущий вопрос пользователя в конец контекста
        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        # сохраняем вопрос пользователя в БД
        await self._messages_repository.add_message(
            user_id=user_id,
            role="user",
            content=prompt,
        )

        # отправляем подготовленный контекст во внешний сервис OpenRouter
        answer = await self._openrouter_client.chat(
            messages=messages,
            temperature=temperature,
        )

        # сохраняем ответ модели в бд
        await self._messages_repository.add_message(
            user_id=user_id,
            role="assistant",
            content=answer,
        )

        return answer
    
    # возвращаем всю историю диалога текущего пользователя
    async def get_history(self, user_id: int) -> list[ChatMessage]:
        return await self._messages_repository.get_all_messages(user_id)
    
    # удаляем историю диалога текущего пользователя
    async def delete_history(self, user_id: int) -> None:
        await self._messages_repository.delete_all_messages(user_id)