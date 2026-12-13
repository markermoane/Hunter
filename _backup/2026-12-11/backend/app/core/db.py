"""Подключение к SQLite через SQLAlchemy 2."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings


def create_engine_from_settings(settings: Settings) -> Engine:
    """Создаёт движок из настроек (для SQLite отключаем check_same_thread)."""
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args)


def create_session_factory(settings: Settings) -> sessionmaker:
    """Фабрика сессий, привязанная к движку из настроек."""
    return sessionmaker(bind=create_engine_from_settings(settings))
