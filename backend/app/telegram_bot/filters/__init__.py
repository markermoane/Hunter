"""Фильтры доступа Telegram-бота (см. навык bot-framework).

Единый источник проверки владельца — функция check_owner; её используют
и фильтр, и middleware (fail closed: нет данных или конфигурации — отказ).
"""

from aiogram.filters import Filter
from aiogram.types import TelegramObject


def check_owner(user_id: object, owner_id: object) -> bool:
    """True только если user_id совпал с настроенным owner_id.

    При отсутствии user_id, owner_id или некорректных значениях — False.
    """
    if owner_id is None or user_id is None:
        return False
    try:
        return int(user_id) == int(owner_id)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False


class IsOwner(Filter):
    """Пропускает только владельца. owner_id приходит из Settings."""

    def __init__(self, owner_id: int | None) -> None:
        self.owner_id = owner_id

    async def __call__(self, event: TelegramObject) -> bool:
        try:
            user = getattr(event, "from_user", None)
            user_id = getattr(user, "id", None) if user is not None else None
        except Exception:  # noqa: BLE001 — fail closed: любая ошибка = отказ
            return False
        return check_owner(user_id, self.owner_id)
