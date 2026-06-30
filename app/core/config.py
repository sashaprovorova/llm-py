from pydantic_settings import BaseSettings, SettingsConfigDict

# описываем все настройки, которые приложение берёт из .env
class Settings(BaseSettings):
    app_name: str
    env: str

    jwt_secret: str
    jwt_alg: str
    access_token_expire_minutes: int

    sqlite_path: str

    openrouter_api_key: str
    openrouter_base_url: str
    openrouter_model: str
    openrouter_site_url: str
    openrouter_app_name: str

    # указываем, что значения нужно читать из файла .env
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

# один общий объект настроек, который импортируется в других файлах
settings = Settings()
