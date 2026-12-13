"""Middleware доступа: только владелец по Telegram-ID (D-007, fail closed).

Регистрируется в main.create_dispatcher на update-observer — проверяет
сообщения и callback query. При ошибке проверки доступ не предоставляется.
"""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.telegram_bot.filters import check_owner

logger = logging.getLogger(__name__)


class IsOwnerMiddleware(BaseMiddleware):
    """Блокирует всех, кроме owner_id; при сбое проверки — блокирует всех."""

    def __init__(self, owner_id: int | None) -> None:
        self.owner_id = owner_id

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            user = getattr(event, "from_user", None)
            user_id = getattr(user, "id", None) if user is not None else None
            allowed = check_owner(user_id, self.owner_id)
        except Exception:
            logger.exception("Ошибка проверки доступа — доступ запрещён")
            return None
        if not allowed:
            logger.info("Заблокировано сообщение от user_id=%r (не владелец)", user_id)
            return None
        return await handler(event, data)
