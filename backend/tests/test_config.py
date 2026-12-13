import pytest

from app.core.config import (
    PROJECT_ROOT,
    ConfigError,
    Settings,
    load_settings,
)


def test_settings_allows_missing_bot_token():
    """Без BOT_TOKEN настройки загружаются (запуск бота блокируется отдельно)."""
    settings = Settings(_env_file=None)
    assert settings.bot_token is None


def test_settings_empty_bot_token_is_none():
    settings = Settings(_env_file=None, bot_token="")
    assert settings.bot_token is None


def test_settings_reads_environment(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:ABC")
    settings = Settings(_env_file=None)
    assert settings.bot_token == "123:ABC"


def test_settings_defaults():
    settings = Settings(_env_file=None, bot_token="123:ABC")
    assert settings.database_url == "sqlite:///data/hunter.db"
    assert settings.ollama_base_url == "http://127.0.0.1:11434"
    assert settings.ollama_model == "gemma4:e2b"


def test_env_file_resolved_to_project_root():
    settings = Settings(_env_file=None, bot_token="t")
    assert settings.model_config["env_file"] == (PROJECT_ROOT / ".env",)


def test_settings_owner_id_from_environment(monkeypatch):
    monkeypatch.setenv("OWNER_ID", "777")
    settings = Settings(_env_file=None)
    assert settings.owner_id == 777


def test_settings_empty_owner_id_is_none():
    settings = Settings(_env_file=None, owner_id="")
    assert settings.owner_id is None


def test_load_settings_invalid_owner_id_raises_config_error(monkeypatch):
    monkeypatch.setenv("OWNER_ID", "не число")
    with pytest.raises(ConfigError, match="owner_id"):
        load_settings()


def test_require_bot_token_missing():
    settings = Settings(_env_file=None)
    with pytest.raises(ConfigError, match="BOT_TOKEN"):
        settings.require_bot_token()


def test_require_bot_token_returns_value():
    settings = Settings(_env_file=None, bot_token="1:ABC")
    assert settings.require_bot_token() == "1:ABC"
