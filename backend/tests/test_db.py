import sqlite3

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.config import PROJECT_ROOT, Settings
from app.core.db import (
    Base,
    create_engine_from_settings,
    create_session_factory,
    resolve_database_url,
    session_scope,
)
from app.core.models import ActionLog


def test_create_engine_from_settings_sqlite_memory():
    settings = Settings(bot_token="t", database_url="sqlite://")
    engine = create_engine_from_settings(settings)
    try:
        with engine.connect():
            pass
    finally:
        engine.dispose()


# --- resolve_database_url (единый источник DATABASE_URL) ---


def test_resolve_database_url_relative_to_project_root():
    url = resolve_database_url("sqlite:///data/hunter.db")
    assert url == "sqlite:///" + (PROJECT_ROOT / "data" / "hunter.db").as_posix()


def test_resolve_database_url_keeps_memory():
    assert resolve_database_url("sqlite:///:memory:") == "sqlite:///:memory:"
    assert resolve_database_url("sqlite://") == "sqlite://"


def test_resolve_database_url_keeps_absolute():
    assert resolve_database_url("sqlite:///C:/temp/x.db") == "sqlite:///C:/temp/x.db"


# --- создание БД и настройки SQLite D-003 ---


def test_engine_creates_db_file_and_connects(tmp_path):
    db_path = tmp_path / "new.db"
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{db_path.as_posix()}",
    )
    engine = create_engine_from_settings(settings)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        assert db_path.exists()
    finally:
        engine.dispose()


def test_sqlite_pragmas_wal_fk_busy_timeout(tmp_path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / 'pragma.db').as_posix()}",
    )
    engine = create_engine_from_settings(settings)
    try:
        with engine.connect() as conn:
            assert conn.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
            assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
            assert conn.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000
    finally:
        engine.dispose()


def test_foreign_keys_enforced(tmp_path):
    """PRAGMA foreign_keys=ON реально запрещает нарушение FK (временная БД)."""
    db_path = tmp_path / "fk.db"
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{db_path.as_posix()}",
    )
    engine = create_engine_from_settings(settings)
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE parent(id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql(
                "CREATE TABLE child(id INTEGER PRIMARY KEY, parent_id INTEGER "
                "REFERENCES parent(id))"
            )
        with pytest.raises(IntegrityError), engine.begin() as conn:
            conn.exec_driver_sql("INSERT INTO child(id, parent_id) VALUES (1, 999)")
    finally:
        engine.dispose()


# --- модель журнала, схема, сессии ---


def test_action_log_registered_in_metadata():
    table = Base.metadata.tables["action_log"]
    assert {c.name for c in table.columns} == {
        "id",
        "created_at",
        "actor",
        "action",
        "target",
        "details",
    }
    assert table.c.id.primary_key
    assert table.c.created_at.nullable is False
    assert table.c.actor.nullable is False
    assert table.c.action.nullable is False
    assert table.c.target.nullable is True
    assert table.c.details.nullable is True
    index_names = {idx.name for idx in table.indexes}
    assert "ix_action_log_created_at" in index_names


def test_session_scope_commits_and_closes(tmp_path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / 'scope.db').as_posix()}",
    )
    engine = create_engine_from_settings(settings)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    try:
        with session_scope(factory) as session:
            session.add(ActionLog(actor="owner", action="test"))
            assert session.is_active
        # после выхода из контекста транзакция завершена и данные сохранены
        assert session.in_transaction() is False
        with factory() as check_session:
            rows = check_session.query(ActionLog).all()
            assert len(rows) == 1
            assert rows[0].actor == "owner"
            assert rows[0].action == "test"
    finally:
        engine.dispose()


def test_session_scope_rollback_on_error(tmp_path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / 'rollback.db').as_posix()}",
    )
    engine = create_engine_from_settings(settings)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    try:
        with pytest.raises(RuntimeError, match="boom"), session_scope(factory) as session:
            session.add(ActionLog(actor="owner", action="will_rollback"))
            raise RuntimeError("boom")
        with factory() as session:
            assert session.query(ActionLog).count() == 0
    finally:
        engine.dispose()


def test_create_session_factory_roundtrip(tmp_path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{(tmp_path / 'factory.db').as_posix()}",
    )
    factory = create_session_factory(settings)
    engine = factory.kw["bind"]
    try:
        Base.metadata.create_all(engine)
        with session_scope(factory) as session:
            session.add(ActionLog(actor="system", action="check"))
        with factory() as session:
            row = session.query(ActionLog).one()
            assert row.actor == "system"
            assert row.action == "check"
    finally:
        engine.dispose()


def test_data_persists_across_reopen(tmp_path):
    """Данные не теряются при повторном открытии (новый engine/factory)."""
    db_path = tmp_path / "persist.db"
    url = f"sqlite:///{db_path.as_posix()}"

    settings = Settings(_env_file=None, database_url=url)
    engine = create_engine_from_settings(settings)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    try:
        with session_scope(factory) as session:
            session.add(ActionLog(actor="owner", action="before_restart"))
    finally:
        engine.dispose()

    # "Перезапуск": новый движок и новая фабрика на тот же файл
    engine2 = create_engine_from_settings(settings)
    factory2 = sessionmaker(bind=engine2)
    try:
        with factory2() as session:
            rows = session.query(ActionLog).all()
            assert len(rows) == 1
            assert rows[0].action == "before_restart"
    finally:
        engine2.dispose()

    # Контроль на уровне sqlite3 (без ORM)
    conn = sqlite3.connect(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM action_log").fetchone()[0]
        assert count == 1
    finally:
        conn.close()
