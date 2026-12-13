"""Middleware для Telegram-бота (пример из навыка bot-framework)."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message

OWNER_ID = 123456


class IsOwnerMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        if event.from_user is None or event.from_user.id != OWNER_ID:
            return None  # чужое обновление игнорируется
        return await handler(event, data)
