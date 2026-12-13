"""Точка входа Hunter AI (запуск Telegram-бота)."""

import asyncio

from aiogram import Bot, Dispatcher

from app.core.config import Settings
from app.telegram_bot.routers import router


def create_dispatcher() -> Dispatcher:
    """Создаёт Dispatcher и подключает роутеры."""
    dp = Dispatcher()
    dp.include_router(router)
    return dp


async def main() -> None:
    settings = Settings()
    bot = Bot(token=settings.bot_token)
    dp = create_dispatcher()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
