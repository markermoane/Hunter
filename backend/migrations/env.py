"""Alembic environment.

DATABASE_URL читается из настроек приложения (Settings читает .env
в корне проекта и не требует BOT_TOKEN). Точка входа alembic — backend/alembic.ini.
"""

import sys
from pathlib import Path

# Добавляем корень backend в sys.path, чтобы импортировать app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config

from app.core import models  # noqa: F401 — регистрирует таблицы в metadata
from app.core.config import Settings
from app.core.db import Base, resolve_database_url

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    """DATABASE_URL из настроек; относительные пути — от корня проекта."""
    return resolve_database_url(Settings().database_url)


config.set_main_option("sqlalchemy.url", get_url())


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
