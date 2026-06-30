from fastapi import APIRouter, Depends, HTTPException, status
from app.api.deps import get_chat_usecase, get_current_user_id
from app.core.errors import ExternalServiceError
from app.schemas.chat import ChatMessagePublic, ChatRequest, ChatResponse
from app.usecases.chat import ChatUseCase

# все эндпоинты из этого файла начинаются с /chat
router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("", response_model=ChatResponse)
async def ask_chat(
    data: ChatRequest,
    user_id: int = Depends(get_current_user_id),
    chat_usecase: ChatUseCase = Depends(get_chat_usecase),
) -> ChatResponse:
    try:
        # user_id берётся из JWT, поэтому запрос к LLM привязан к текущему пользователю
        answer = await chat_usecase.ask(
            user_id=user_id,
            prompt=data.prompt,
            system=data.system,
            max_history=data.max_history,
            temperature=data.temperature,
        )
        return ChatResponse(answer=answer)
    except ExternalServiceError as error:
        # ошибка OpenRouter не роняет приложение, а возвращается как 502
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error

@router.get("/history", response_model=list[ChatMessagePublic])
async def get_history(
    user_id: int = Depends(get_current_user_id),
    chat_usecase: ChatUseCase = Depends(get_chat_usecase),
) -> list[ChatMessagePublic]:
    # возвращаем только историю пользователя из текущего JWT
    return await chat_usecase.get_history(user_id)

@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
async def delete_history(
    user_id: int = Depends(get_current_user_id),
    chat_usecase: ChatUseCase = Depends(get_chat_usecase),
) -> None:
    # удаляем историю только текущего пользователя
    await chat_usecase.delete_history(user_id)