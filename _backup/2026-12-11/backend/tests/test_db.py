from app.core.config import Settings
from app.core.db import create_engine_from_settings


def test_create_engine_from_settings_sqlite_memory():
    settings = Settings(bot_token="t", database_url="sqlite://")
    engine = create_engine_from_settings(settings)
    try:
        with engine.connect():
            pass
    finally:
        engine.dispose()
