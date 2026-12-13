"""Настройки приложения.

Файл настроек ищется относительно корня проекта (независимо от текущей
рабочей директории запуска), поэтому .env находится в корне проекта.
"""

from pathlib import Path

from pydantic import ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> корень проекта
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class ConfigError(RuntimeError):
    """Понятная ошибка конфигурации (без секретов в сообщении)."""


class Settings(BaseSettings):
    """Параметры приложения (переменные окружения имеют приоритет).

    bot_token и owner_id не обязательны: приложение может инициализироваться
    без Telegram-токена (БД, миграции, тесты). Запуск бота требует токена —
    см. require_bot_token().
    """

    model_config = SettingsConfigDict(env_file=(ENV_FILE,))

    bot_token: str | None = None
    owner_id: int | None = None
    database_url: str = "sqlite:///data/hunter.db"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma4:e2b"
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str | None = None

    @field_validator("bot_token", "owner_id", mode="before")
    @classmethod
    def _empty_str_is_none(cls, value: object) -> object:
        """Пустая строка из .env (=) эквивалентна отсутствию значения."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    def require_bot_token(self) -> str:
        """Возвращает токен или поднимает понятную ConfigError."""
        if not self.bot_token:
            raise ConfigError(
                "BOT_TOKEN не задан. Скопируйте .env.example в .env "
                "(в корне проекта) и укажите токен от BotFather."
            )
        return self.bot_token


def load_settings() -> Settings:
    """Загружает настройки, превращая ошибки Pydantic в понятный ConfigError."""
    try:
        return Settings()
    except ValidationError as exc:
        details = "; ".join(
            f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        raise ConfigError(f"Ошибка конфигурации: {details}") from None
