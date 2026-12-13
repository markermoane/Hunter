"""Главное меню владельца (inline-кнопки)."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# callback_data для разделов меню (пока разделы не реализованы)
MENU_NEW_ORDER = "menu:new_order"
MENU_INBOX = "menu:inbox"
MENU_STATS = "menu:stats"
MENU_SETTINGS = "menu:settings"
MENU_HELP = "menu:help"

MAIN_MENU_BUTTONS: tuple[tuple[str, str], ...] = (
    ("➕ Новый заказ", MENU_NEW_ORDER),
    ("📥 Входящие", MENU_INBOX),
    ("📊 Статистика", MENU_STATS),
    ("⚙️ Настройки", MENU_SETTINGS),
    ("ℹ️ Помощь", MENU_HELP),
)

# Тексты-заглушки для разделов в разработке
WIP_MESSAGES: dict[str, str] = {
    MENU_NEW_ORDER: "Раздел «Новый заказ» в разработке. Скоро здесь можно будет добавить заказ вручную.",
    MENU_INBOX: "Раздел «Входящие» в разработке. Скоро здесь будут новые заказы.",
    MENU_STATS: "Раздел «Статистика» в разработке. Скоро здесь появятся метрики.",
    MENU_SETTINGS: "Раздел «Настройки» в разработке. Скоро здесь можно будет изменить параметры.",
}

HELP_TEXT = (
    "Hunter AI — помощник для поиска и разбора заказов.\n\n"
    "Доступные команды сейчас:\n"
    "/start — главное меню\n"
    "/help — эта подсказка\n\n"
    "Остальные разделы пока в разработке."
)


def build_main_menu() -> InlineKeyboardMarkup:
    """Строит inline-клавиатуру главного меню."""
    rows = [
        [InlineKeyboardButton(text=text, callback_data=callback_data)]
        for text, callback_data in MAIN_MENU_BUTTONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)
