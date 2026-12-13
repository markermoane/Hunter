---
name: bot-framework
description: Правила Telegram-бота Hunter AI на aiogram 3: Router/Dispatcher, асинхронные handlers, регистрация, inline клавиатуры, callback query, middleware и filters, обработка ошибок, безопасность (владелец по Telegram ID, защита повторных нажатий, D-011), бизнес-логика вне Telegram-слоя. Не использовать FSM в MVP.
---

# Bot Framework (aiogram 3)

Правила для разработки Telegram-интерфейса Hunter AI на aiogram 3. Опираются на ARCHITECTURE.md, DECISIONS.md и skill `hunter-ai-engineering`. Здесь описаны только специфические правила Telegram-слоя; общие правила разработки (порядок работы, тестирование) см. `hunter-ai-engineering`, `python-tdd`, `systematic-debugging`.

## Общие правила

- Только aiogram 3. Других фреймворков и новых зависимостей нет (D-002; не добавлять зависимости без необходимости).
- Все handlers асинхронные.
- Handler координирует компоненты (orders, crm, knowledge, ai), но не содержит бизнес-логику. Бизнес-логика находится вне Telegram-слоя.
- Не создавать отдельные серверы и веб-панели (D-006, D-018; ARCHITECTURE §16).
- Не обходить ограничения и защиту Telegram (D-012).
- Не менять ARCHITECTURE.md и DECISIONS.md; не менять архитектуру Hunter AI.

## Структура

Следует структуре из ARCHITECTURE.md §15 (папка `backend/app/telegram_bot/`), с разделением подсистем. Структура `telegram_bot/`:

- routers — каталог `routers/` (Dispatcher и Router, `include_router`);
- keyboards — каталог `keyboards/` (inline-клавиатуры; кнопки карточки из §10.2);
- middlewares — каталог `middlewares/` (owner check, логирование важных действий);
- handlers — `handlers/`;
- confirmations — `confirmations.py` (D-011);
- filters — каталог `filters/` (в том числе фильтр владельца).

Бизнес-логика живёт вне `telegram_bot/` (components orders, crm, knowledge, ai).

## Router и Dispatcher

- `Router(*, name: str | None = None)`; имя опционально, для отладки.
- `Dispatcher` — корневой Router.
- `include_router(router: Router) -> Router` — встраивает другой роутер в текущий.
- Стандартная организация: `dp = Dispatcher()`, `router = Router()`, `dp.include_router(router)`.

## Регистрация handlers

- Декораторная регистрация по observer'ам: `@router.message()`, `@router.callback_query()`, `@router.errors()` и др.
- Регистрация по фильтрам: `@router.message(Command("..."))`, `@router.message(F.text...)`.
- Регистрация через register: `router.message.register(handler, filter)`.
- Class-based handlers (например, `CallbackQueryHandler`) реализуют метод `handle`.

## Inline клавиатуры

- Кнопки inline: `InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="...", callback_data="...")]])`.
- `callback_data` — данные callback query (1–64 байта).
- Пример: см. «Шаблоны».

## Callback query

- Регистрация: `@router.callback_query()`.
- Handler получает `CallbackQuery`; свойства: `from_user`, `message`, `callback_data` (alias `data`).
- Ответ — `await callback_query.answer(text=..., show_alert=...)`.
- Проверка callback-запросов: проверяй `callback_data` (ожидаемое действие) и `from_user` (владелец).
- Пример: см. «Шаблоны».

## Middleware и filters

- Middleware должен быть классом на основе `BaseMiddleware` (из `aiogram`) или любой async callable; регистрируется для нужного scope (`router.message.middleware(...)` и т.п.).
- Доступ только владельцу по Telegram ID — через middleware и через filter (см. «Шаблоны»).
- Filters применяются при регистрации обработчиков и в middleware.

## Обработка ошибок

### Ошибки Telegram API

- Базовый класс: `TelegramAPIError`; специфические: `TelegramBadRequest`, `TelegramUnauthorized`, `TelegramForbidden`, `TelegramNotFound`, `TelegramRetryAfter` и др.
- В handlers лови `TelegramAPIError` (или специфический подкласс), логируй и сообщай пользователю через `message.answer` / `callback_query.answer`. Не молча игноряй.

### Ошибки внутри обработчиков

- Router-level error handler: `@router.error(...)` с фильтрами (например, `ExceptionTypeFilter(MyCustomError)` и `F.update.message.as_("message")`).
- Handler получает `ErrorEvent` (поля `update`, `exception`); первый подходящий handler останавливает распространение.
- Не использовать `except Exception: pass`.

## Безопасность и подтверждения (D-011)

- Доступ только владельцу по Telegram ID (см. middleware и filter выше).
- Для отправки, изменения статуса «оплачено», удаления, массовых действий — только подтверждение.
- Механизм (D-011): одноразовый токен; срок действия; хэш содержимого; журнал; защита от повторного использования.
- Это защищает и от повторных нажатий.

## D-022, D-019, FSM

- D-022: финансовые расчёты выполняет Python, не LLM.
- D-019: фоновые задачи через APScheduler в том же процессе; задачи идемпотентны; состояние хранится в базе.
- FSM не использовать в MVP без необходимости. APScheduler и FSM не заменяют друг друга: APScheduler — расписание фоновых задач; FSM — состояние многошаговых диалогов.
- Если в будущем появятся сценарии многошаговых диалогов, рассмотреть FSM (State, StatesGroup, FSMContext) отдельно.

## Шаблоны (компактные примеры)

### Router и handler

```python
from aiogram import Router
from aiogram.types import Message

router = Router(name="hunter")


@router.message()
async def message_handler(message: Message) -> None:
    await message.answer("Hello!")
```

### Inline keyboard

```python
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


async def send_kb(message) -> None:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Анализировать", callback_data="analyze")],
        ]
    )
    await message.answer("...", reply_markup=kb)
```

### Callback query

```python
from aiogram.types import CallbackQuery


@router.callback_query()
async def button_handler(callback_query: CallbackQuery) -> None:
    await callback_query.answer(text="OK")
```

### Middleware проверки владельца

```python
from typing import Any, Awaitable, Callable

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
```

Регистрация: `router.message.middleware(IsOwnerMiddleware())`. Для callback query регистрируй аналогично через `router.callback_query.middleware(...)`.

### Filter владельца

```python
from aiogram.filters import Filter

OWNER_ID = 123456


class IsOwner(Filter):
    async def __call__(self, event) -> bool:
        user = getattr(event, "from_user", None)
        return user is not None and user.id == OWNER_ID
```

Использование: `@router.message(IsOwner())` или `router.message.register(handler, IsOwner())`.

### FSM как необязательный пример для будущего расширения

- В MVP не используется.
- Если понадобится многошаговый диалог, возможна работа через aiogram.fsm: `State`, `StatesGroup`, `FSMContext`.

## Тестирование

- Тестировать handlers без реального Telegram API: замокать `message.answer`, `bot` и т.п. (Mock на границах — skill python-tdd).
- Проверять: права доступа (владелец/чужой), callback (валидация `callback_data`, отклик `callback_query.answer`), ошибки (`TelegramAPIError`, `ErrorEvent`).
- Фактически запускать тесты; не считать концептальные проверки пройденными (skills python-tdd, systematic-debugging).

## Ограничения

- Не изменять ARCHITECTURE.md и DECISIONS.md.
- Не менять существующие навыки.
- Не устанавливать зависимости.
- Не создавать файлы приложения (только SKILL.md в bot-framework).
- Не менять архитектуру Hunter AI.
