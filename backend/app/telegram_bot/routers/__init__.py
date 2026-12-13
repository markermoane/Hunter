"""Роутеры Hunter AI (Dispatcher и Router, include_router)."""

from aiogram import Router

from app.telegram_bot.handlers.start import router as start_router

router = Router(name="hunter")
router.include_router(start_router)
