from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from app.api.deps import get_auth_usecase, get_current_user_id
from app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.usecases.auth import AuthUseCase

# все эндпоинты из этого файла начинаются с /auth
router = APIRouter(prefix="/auth", tags=["auth"])

@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    auth_usecase: AuthUseCase = Depends(get_auth_usecase),
) -> UserPublic:
    try:
        # роут только передаёт данные в usecase, а не работает с бд напрямую
        return await auth_usecase.register(
            email=data.email,
            password=data.password,
        )
    except ConflictError as error:
        # email уже занят, возвращаем HTTP 409
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

@router.post("/login", response_model=TokenResponse)
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    auth_usecase: AuthUseCase = Depends(get_auth_usecase),
) -> TokenResponse:
    try:
        # в OAuth2PasswordRequestForm поле username используется как email
        token = await auth_usecase.login(
            email=form.username,
            password=form.password,
        )
        return TokenResponse(access_token=token)
    except UnauthorizedError as error:
        # неверный email или пароль, возвращаем HTTP 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

@router.get("/me", response_model=UserPublic)
async def get_me(
    user_id: int = Depends(get_current_user_id),
    auth_usecase: AuthUseCase = Depends(get_auth_usecase),
) -> UserPublic:
    try:
        # user_id берётся из jwt, поэтому возвращается профиль текущего пользователя
        return await auth_usecase.get_profile(user_id)
    except NotFoundError as error:
         # если пользователь из токена не найден в бд
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error