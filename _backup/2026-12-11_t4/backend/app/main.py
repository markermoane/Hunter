"""Точка входа Hunter AI (запуск Telegram-бота)."""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from app.core.config import ConfigError, Settings, load_settings
from app.core.db import create_engine_from_settings
from app.core.logging import setup_logging
from app.telegram_bot.middlewares import IsOwnerMiddleware
from app.telegram_bot.routers import router

logger = logging.getLogger(__name__)


def create_dispatcher(settings: Settings) -> Dispatcher:
    """Создаёт Dispatcher, подключает роутеры и проверку владельца.

    Middleware вешается на update-observer — проверяет и сообщения,
    и callback query (fail closed, см. IsOwnerMiddleware).
    """
    dp = Dispatcher()
    dp.include_router(router)
    dp.update.outer_middleware(IsOwnerMiddleware(owner_id=settings.owner_id))
    return dp


def init_database(settings: Settings) -> None:
    """Проверяет, что база открывается. Telegram-токен не требуется."""
    engine = create_engine_from_settings(settings)
    try:
        with engine.connect():
            pass
    finally:
        engine.dispose()


def initialize(settings: Settings) -> None:
    """Инициализация приложения без Telegram: логирование и проверка базы."""
    setup_logging()
    init_database(settings)
    if settings.owner_id is None:
        logger.warning(
            "OWNER_ID не задан — бот будет блокировать всех пользователей (fail closed)."
        )


async def run_bot(settings: Settings) -> None:
    """Запускает polling. Требует BOT_TOKEN (проверяется до Bot())."""
    token = settings.require_bot_token()
    bot = Bot(token=token)
    dp = create_dispatcher(settings)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def main(settings: Settings | None = None) -> None:
    """Сценарий запуска: настройки -> логи -> база -> Telegram."""
    settings = settings if settings is not None else load_settings()
    initialize(settings)
    asyncio.run(run_bot(settings))


if __name__ == "__main__":
    try:
        main()
    except ConfigError as exc:
        print(f"Ошибка конфигурации: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
