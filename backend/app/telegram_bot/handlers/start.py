"""Обработчики /start, /help и кнопок главного меню."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.telegram_bot.keyboards.main_menu import (
    HELP_TEXT,
    MENU_HELP,
    WIP_MESSAGES,
    build_main_menu,
)

router = Router(name="start")

WELCOME_TEXT = (
    "Привет! Это Hunter AI — панель владельца.\n"
    "Выберите раздел. Функции, которые ещё не готовы, помечены честно."
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Показывает главное меню владельцу."""
    await message.answer(WELCOME_TEXT, reply_markup=build_main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Показывает короткую справку."""
    await message.answer(HELP_TEXT, reply_markup=build_main_menu())


@router.callback_query(F.data == MENU_HELP)
async def cb_help(callback: CallbackQuery) -> None:
    """Показывает справку по кнопке меню."""
    await callback.answer()
    if callback.message:
        await callback.message.answer(HELP_TEXT, reply_markup=build_main_menu())


@router.callback_query(F.data.in_(set(WIP_MESSAGES)))
async def cb_wip_section(callback: CallbackQuery) -> None:
    """Честный ответ для разделов, которые ещё не реализованы."""
    text = WIP_MESSAGES.get(callback.data or "", "Этот раздел пока в разработке.")
    await callback.answer(text, show_alert=True)
