"""Подключение к SQLite через SQLAlchemy 2 (D-003, D-004)."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import PROJECT_ROOT, Settings

SQLITE_PREFIX = "sqlite:///"
BUSY_TIMEOUT_MS = 5000


class Base(DeclarativeBase):
    """Единый источник metadata для моделей и Alembic."""


def resolve_database_url(url: str) -> str:
    """Относительный путь SQLite привязывается к корню проекта.

    Единый источник URL — Settings; привязка к PROJECT_ROOT гарантирует,
    что база создаётся в одном месте независимо от рабочей директории.
    """
    if not url.startswith(SQLITE_PREFIX):
        return url
    path_part = url[len(SQLITE_PREFIX):]
    if not path_part or path_part.startswith(":memory:"):
        return url
    path = Path(path_part)
    if path.is_absolute():
        return url
    absolute = (PROJECT_ROOT / path).resolve()
    return SQLITE_PREFIX + absolute.as_posix()


def _apply_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    """Настройки SQLite из D-003: WAL, внешние ключи, busy_timeout."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    finally:
        cursor.close()


def create_engine_from_settings(settings: Settings) -> Engine:
    """Создаёт движок; для SQLite включает настройки D-003."""
    database_url = resolve_database_url(settings.database_url)
    if not database_url.startswith("sqlite"):
        return create_engine(database_url)
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    event.listen(engine, "connect", _apply_sqlite_pragmas)
    return engine


def create_session_factory(settings: Settings) -> sessionmaker:
    """Фабрика сессий, привязанная к движку из настроек."""
    return sessionmaker(bind=create_engine_from_settings(settings))


@contextmanager
def session_scope(factory: sessionmaker) -> Iterator[Session]:
    """Короткая транзакция: commit при успехе, rollback при ошибке, close."""
    session = factory()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()
