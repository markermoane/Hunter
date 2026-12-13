"""Настройки приложения.

Файл настроек ищется относительно корня проекта (независимо от текущей
рабочей директории запуска), поэтому .env находится в корне проекта.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> корень проекта
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Параметры приложения (переменные окружения имеют приоритет)."""

    model_config = SettingsConfigDict(env_file=(ENV_FILE,))

    bot_token: str
    database_url: str = "sqlite:///data/hunter.db"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma4:e2b"
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str | None = None
