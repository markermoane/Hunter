"""Тесты T-4: /start, главное меню, регистрация роутеров (без реального Telegram)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.telegram_bot.handlers.start import cmd_help, cmd_start
from app.telegram_bot.handlers.start import router as start_router
from app.telegram_bot.keyboards.main_menu import (
    HELP_TEXT,
    MAIN_MENU_BUTTONS,
    MENU_HELP,
    MENU_INBOX,
    MENU_NEW_ORDER,
    MENU_SETTINGS,
    MENU_STATS,
    WIP_MESSAGES,
    build_main_menu,
)
from app.telegram_bot.middlewares import IsOwnerMiddleware
from app.telegram_bot.routers import router as root_router

OWNER_ID = 123456


def _make_message(user_id: int | None = 111) -> SimpleNamespace:
    msg = SimpleNamespace()
    msg.from_user = SimpleNamespace(id=user_id) if user_id is not None else None
    msg.text = "/start"
    msg.answer = AsyncMock()
    return msg


def _make_callback(data: str, user_id: int | None = OWNER_ID) -> SimpleNamespace:
    cb = SimpleNamespace()
    cb.from_user = SimpleNamespace(id=user_id) if user_id is not None else None
    cb.data = data
    cb.message = SimpleNamespace(answer=AsyncMock())
    cb.answer = AsyncMock()
    return cb


# --- главное меню ---


def test_main_menu_has_expected_sections():
    keyboard = build_main_menu()
    callbacks = [btn.callback_data for row in keyboard.inline_keyboard for btn in row]
    assert callbacks == [
        MENU_NEW_ORDER,
        MENU_INBOX,
        MENU_STATS,
        MENU_SETTINGS,
        MENU_HELP,
    ]


def test_main_menu_buttons_have_text_and_callbacks():
    assert len(MAIN_MENU_BUTTONS) == 5
    assert all(text and callback for text, callback in MAIN_MENU_BUTTONS)
    assert set(WIP_MESSAGES) == {MENU_NEW_ORDER, MENU_INBOX, MENU_STATS, MENU_SETTINGS}


def test_help_text_is_honest_and_non_empty():
    assert "/start" in HELP_TEXT
    assert "в разработке" in HELP_TEXT.lower() or "разработке" in HELP_TEXT


# --- /start и /help ---


@pytest.mark.asyncio
async def test_start_handler_sends_menu_to_owner():
    message = _make_message(user_id=OWNER_ID)
    await cmd_start(message)
    message.answer.assert_awaited_once()
    args, kwargs = message.answer.await_args
    assert "Hunter AI" in args[0]
    assert kwargs["reply_markup"] == build_main_menu()


@pytest.mark.asyncio
async def test_help_handler_sends_help():
    message = _make_message(user_id=OWNER_ID)
    await cmd_help(message)
    message.answer.assert_awaited_once()
    args, kwargs = message.answer.await_args
    assert args[0] == HELP_TEXT
    assert kwargs["reply_markup"] == build_main_menu()


# --- callback-кнопки меню (разделы в разработке) ---


@pytest.mark.asyncio
async def test_wip_callback_answers_with_placeholder():
    from app.telegram_bot.handlers.start import cb_wip_section

    callback = _make_callback(MENU_INBOX, user_id=OWNER_ID)
    await cb_wip_section(callback)
    callback.answer.assert_awaited_once()
    args, kwargs = callback.answer.await_args
    assert "разработке" in args[0].lower()
    assert kwargs.get("show_alert") is True


@pytest.mark.asyncio
async def test_help_callback_answers_and_shows_help():
    from app.telegram_bot.handlers.start import cb_help

    callback = _make_callback(MENU_HELP, user_id=OWNER_ID)
    await cb_help(callback)
    callback.answer.assert_awaited_once()
    callback.message.answer.assert_awaited_once()
    args, _kwargs = callback.message.answer.await_args
    assert args[0] == HELP_TEXT


# --- доступ: middleware блокирует посторонних / без owner_id ---


@pytest.mark.asyncio
async def test_middleware_blocks_stranger_for_start():
    called = []

    async def handler(event, data):
        called.append(event)
        return "ok"

    mw = IsOwnerMiddleware(owner_id=OWNER_ID)
    result = await mw(handler, _make_message(user_id=999), {})
    assert result is None
    assert called == []


@pytest.mark.asyncio
async def test_middleware_blocks_missing_user_for_start():
    called = []

    async def handler(event, data):
        called.append(event)
        return "ok"

    mw = IsOwnerMiddleware(owner_id=OWNER_ID)
    result = await mw(handler, _make_message(user_id=None), {})
    assert result is None
    assert called == []


@pytest.mark.asyncio
async def test_middleware_blocks_when_owner_id_missing():
    """Без owner_id доступ закрыт даже для 'владельца' (fail closed)."""
    called = []

    async def handler(event, data):
        called.append(event)
        return "ok"

    mw = IsOwnerMiddleware(owner_id=None)
    result = await mw(handler, _make_message(user_id=OWNER_ID), {})
    assert result is None
    assert called == []


@pytest.mark.asyncio
async def test_middleware_allows_owner_for_start():
    async def handler(event, data):
        return "ok"

    mw = IsOwnerMiddleware(owner_id=OWNER_ID)
    result = await mw(handler, _make_message(user_id=OWNER_ID), {})
    assert result == "ok"


# --- регистрация роутеров/обработчиков ---


def test_start_router_has_handlers():
    assert len(start_router.message.handlers) >= 2
    assert len(start_router.callback_query.handlers) >= 2


def test_root_router_includes_start_router():
    names = [getattr(r, "name", None) for r in root_router.sub_routers]
    assert "start" in names


def test_root_router_is_named_hunter():
    assert root_router.name == "hunter"
