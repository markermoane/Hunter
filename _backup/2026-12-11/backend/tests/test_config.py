import pytest
from pydantic import ValidationError

from app.core.config import PROJECT_ROOT, Settings


def test_settings_requires_bot_token():
    with pytest.raises(ValidationError):
        Settings()


def test_settings_reads_environment(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:ABC")
    settings = Settings()
    assert settings.bot_token == "123:ABC"


def test_settings_defaults():
    settings = Settings(bot_token="123:ABC")
    assert settings.database_url == "sqlite:///data/hunter.db"
    assert settings.ollama_base_url == "http://127.0.0.1:11434"
    assert settings.ollama_model == "gemma4:e2b"


def test_env_file_resolved_to_project_root():
    settings = Settings(bot_token="t")
    assert settings.model_config["env_file"] == (PROJECT_ROOT / ".env",)
