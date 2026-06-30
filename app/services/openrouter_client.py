import httpx
from app.core.config import settings
from app.core.errors import ExternalServiceError


class OpenRouterClient:
    async def chat( self, messages: list[dict[str, str]], temperature: float,
    ) -> str:
        # собираем url эндпоинта OpenRouter для chat completions
        url = f"{settings.openrouter_base_url}/chat/completions"

        # заголовки нужны для авторизации и идентификации приложения в OpenRouter
        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_app_name,
        }

        # тело запроса: модель, история сообщений и температура ответа
        payload = {
            "model": settings.openrouter_model,
            "messages": messages,
            "temperature": temperature,
        }

        try:
            # асинхронно отправляем POST-запрос к внешнему api
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post( url, headers=headers, json=payload)
        except httpx.HTTPError as error:
            # если не удалось подключиться к OpenRouter.
            raise ExternalServiceError("Failed to connect to OpenRouter") from error

        # если OpenRouter вернул ошибочный статус, передаём это в api слой
        if response.status_code >= 400:
            raise ExternalServiceError(
                f"OpenRouter error: {response.status_code} {response.text}"
            )

        data = response.json()

        try:
            # достаём текст ответа модели из json ответа OpenRouter
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            # если структура ответа не такая, как ожидалось
            raise ExternalServiceError("Invalid response from OpenRouter") from error