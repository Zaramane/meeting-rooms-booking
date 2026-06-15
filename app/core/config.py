from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения. Значения берутся из переменных окружения / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # БД
    database_url: str = (
        "postgresql+asyncpg://booking:booking@localhost:5432/booking"
    )

    # JWT
    secret_key: str = "CHANGE_ME_IN_PRODUCTION_super_secret_key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Прочее
    app_title: str = "Сервис бронирования переговорных комнат"
    seed_demo_data: bool = True  # создавать демо-комнаты и пользователей при старте


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
