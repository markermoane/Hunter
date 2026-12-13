"""Filters для Telegram-бота (пример из навыка bot-framework)."""

from aiogram.filters import Filter

OWNER_ID = 123456


class IsOwner(Filter):
    async def __call__(self, event) -> bool:
        user = getattr(event, "from_user", None)
        return user is not None and user.id == OWNER_ID
