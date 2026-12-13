"""Тесты проверки владельца (T-2): фильтр, middleware, fail closed."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.main import create_dispatcher
from app.telegram_bot.filters import IsOwner, check_owner
from app.telegram_bot.middlewares import IsOwnerMiddleware

OWNER = 123456


class FakeEvent:
    """Событие с (опциональным) пользователем."""

    def __init__(self, user_id: int | None = None) -> None:
        self.from_user = (
            SimpleNamespace(id=user_id) if user_id is not None else None
        )


class BrokenEvent:
    """Событие, у которого доступ к from_user падает."""

    @property
    def from_user(self):
        raise RuntimeError("broken event")


async def _record_handler(event, data):
    return "handled"


# --- check_owner (единая точка проверки) ---


def test_owner_passes():
    assert check_owner(OWNER, OWNER) is True


def test_stranger_blocked():
    assert check_owner(999, OWNER) is False


def test_missing_user_id_blocked():
    assert check_owner(None, OWNER) is False


def test_missing_owner_config_blocks_everyone():
    """Некорректная конфигурация не открывает доступ (fail closed)."""
    assert check_owner(OWNER, None) is False


def test_non_numeric_values_fail_closed():
    assert check_owner("abc", OWNER) is False
    assert check_owner(OWNER, "abc") is False


# --- фильтр IsOwner ---


@pytest.mark.asyncio
async def test_filter_allows_owner():
    assert await IsOwner(owner_id=OWNER)(FakeEvent(OWNER)) is True


@pytest.mark.asyncio
async def test_filter_blocks_stranger():
    assert await IsOwner(owner_id=OWNER)(FakeEvent(999)) is False


@pytest.mark.asyncio
async def test_filter_blocks_missing_user():
    assert await IsOwner(owner_id=OWNER)(FakeEvent(None)) is False


@pytest.mark.asyncio
async def test_filter_unconfigured_blocks_owner():
    assert await IsOwner(owner_id=None)(FakeEvent(OWNER)) is False


@pytest.mark.asyncio
async def test_filter_broken_event_fail_closed():
    assert await IsOwner(owner_id=OWNER)(BrokenEvent()) is False


# --- middleware IsOwnerMiddleware ---


@pytest.mark.asyncio
async def test_middleware_allows_owner():
    mw = IsOwnerMiddleware(owner_id=OWNER)
    result = await mw(_record_handler, FakeEvent(OWNER), {})
    assert result == "handled"


@pytest.mark.asyncio
async def test_middleware_blocks_stranger_without_handler():
    called = []

    async def handler(event, data):
        called.append(True)
        return "handled"

    mw = IsOwnerMiddleware(owner_id=OWNER)
    result = await mw(handler, FakeEvent(999), {})
    assert result is None
    assert called == []


@pytest.mark.asyncio
async def test_middleware_blocks_missing_user():
    mw = IsOwnerMiddleware(owner_id=OWNER)
    assert await mw(_record_handler, FakeEvent(None), {}) is None


@pytest.mark.asyncio
async def test_middleware_unconfigured_blocks_owner():
    """OWNER_ID не задан — доступ закрыт для всех."""
    mw = IsOwnerMiddleware(owner_id=None)
    assert await mw(_record_handler, FakeEvent(OWNER), {}) is None


@pytest.mark.asyncio
async def test_middleware_broken_event_fail_closed():
    called = []

    async def handler(event, data):
        called.append(True)
        return "handled"

    mw = IsOwnerMiddleware(owner_id=OWNER)
    result = await mw(handler, BrokenEvent(), {})
    assert result is None
    assert called == []


# --- регистрация в приложении ---


def test_dispatcher_registers_owner_middleware():
    """Middleware регистрируется на update-observer диспетчера.

    Вызывается один раз за сессию: aiogram не позволяет подключить
    общий роутер к двум диспетчерам.
    """
    dp = create_dispatcher(Settings(_env_file=None, owner_id=OWNER))
    owners = [
        m for m in dp.update.outer_middleware if isinstance(m, IsOwnerMiddleware)
    ]
    assert len(owners) == 1
    assert owners[0].owner_id == OWNER
