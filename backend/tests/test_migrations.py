"""Миграции Alembic проверяются на временной БД (data/hunter.db не трогаем)."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _run_alembic(args: list[str], database_url: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _tables(db_path: Path) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        return {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    finally:
        conn.close()


def _columns(db_path: Path, table: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    try:
        return list(conn.execute(f"PRAGMA table_info({table})"))
    finally:
        conn.close()


def test_upgrade_head_creates_action_log(tmp_path):
    db_path = tmp_path / "mig.db"
    url = "sqlite:///" + db_path.as_posix()
    result = _run_alembic(["upgrade", "head"], url)
    assert result.returncode == 0, result.stderr
    tables = _tables(db_path)
    assert "action_log" in tables
    assert "alembic_version" in tables

    # схема action_log соответствует модели/миграции
    cols = {row[1]: row for row in _columns(db_path, "action_log")}
    assert set(cols) == {"id", "created_at", "actor", "action", "target", "details"}
    assert cols["id"][5] == 1  # pk
    assert cols["created_at"][3] == 1  # not null
    assert cols["actor"][3] == 1
    assert cols["action"][3] == 1
    assert cols["target"][3] == 0  # nullable
    assert cols["details"][3] == 0


def test_upgrade_head_is_idempotent(tmp_path):
    """Повторное применение не ломает базу и не создаёт дублей."""
    db_path = tmp_path / "mig2.db"
    url = "sqlite:///" + db_path.as_posix()
    first = _run_alembic(["upgrade", "head"], url)
    second = _run_alembic(["upgrade", "head"], url)
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert _tables(db_path) >= {"action_log", "alembic_version"}


def test_upgrade_head_preserves_existing_data(tmp_path):
    """Повторный upgrade head не теряет существующие записи."""
    db_path = tmp_path / "mig_data.db"
    url = "sqlite:///" + db_path.as_posix()
    first = _run_alembic(["upgrade", "head"], url)
    assert first.returncode == 0, first.stderr

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO action_log(actor, action, target, details, created_at) "
            "VALUES ('owner', 'keep', 't1', 'd', '2026-12-11 00:00:00')"
        )
        conn.commit()
    finally:
        conn.close()

    second = _run_alembic(["upgrade", "head"], url)
    assert second.returncode == 0, second.stderr

    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT actor, action, target, details FROM action_log"
        ).fetchall()
        assert rows == [("owner", "keep", "t1", "d")]
    finally:
        conn.close()


def test_current_reports_head(tmp_path):
    db_path = tmp_path / "mig3.db"
    url = "sqlite:///" + db_path.as_posix()
    upgrade = _run_alembic(["upgrade", "head"], url)
    assert upgrade.returncode == 0, upgrade.stderr
    current = _run_alembic(["current"], url)
    assert current.returncode == 0, current.stderr
    assert "(head)" in (current.stdout + current.stderr)
