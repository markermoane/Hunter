from pathlib import Path

root = Path(r"D:\Projects\HunterAI")
tasks = (root / "TASKS.md").read_text(encoding="utf-8")
prog = (root / "PROGRESS.md").read_text(encoding="utf-8")

tasks_tail = tasks[tasks.find("## Критерии проверки"):] if "## Критерии проверки" in tasks else ""
prog_tail = prog[prog.find("### 2026-12-11 — Проверка состояния после остановки сессии"):] if "### 2026-12-11 — Проверка состояния после остановки сессии" in prog else ""

new_tasks = r"""# TASKS.md

Обновлено: 2026-12-11

## Текущие задачи (Stage 1)

1. **[T-5] Планировщик APScheduler** — каркас запуска/остановки в `main`, минимум 1 идемпотентная тестовая задача (D-019, критерий этапа 1).
2. **[T-6] Health-check Ollama/DeepSeek при старте** — GET `/api/tags`, лог; DeepSeek только при наличии ключа.
3. **[T-7] Резервные копии и журнал действий** — минимальный backup SQLite, запись в `action_log` (таблица уже есть).
4. **[T-9] Инициализация приложения** — `setup_logging()` уже вызывается в `initialize()`; проверить graceful shutdown / обработку ошибок polling (безопасно, без токена).
5. **[T-10] Доработка конфига под ARCHITECTURE §7.2/§8.3** — OWNER_ID уже есть; остаются `OLLAMA_NUM_CTX/KEEP_ALIVE/TIMEOUT`, TZ и поля DeepSeek по мере этапа 3.
6. **[D-021] Тесты-диагностика Gemma 4 E2B** — JSON/извлечение/анализ/время ответа (ручные замеры уже частично есть; оформить как проверяемый сценарий этапа 1).

## Выполнено (фактически)

- **T-1 (2026-12-11):** конфигурация/запуск — `Settings` загружается без BOT_TOKEN, пустые значения = None, `load_settings()` даёт понятную `ConfigError`, `require_bot_token()` для явного требования токена; `main.py` — `initialize()` (логирование + проверка БД) работает без токена, polling требует токен.
- **T-2 (2026-12-11):** безопасность владельца — единый `check_owner` (fail closed), `IsOwner`/`IsOwnerMiddleware` берут `owner_id` из `Settings`, middleware зарегистрирован на `dp.update.outer_middleware` в `create_dispatcher`; тесты доступа.
- **T-3 (2026-12-11):** БД/миграции — `core/db.py` (Base, resolve_database_url, engine с WAL+foreign_keys+busy_timeout, session factory, `session_scope`), модель `ActionLog`, `migrations/env.py` читает `DATABASE_URL` без требования BOT_TOKEN и имеет `target_metadata`; создана и применена миграция `9b8faec2d005_create_action_log` (временная и проектная БД на head); тесты БД/миграций.
- **T-4 (2026-12-11):** первый Telegram-интерфейс владельца — `/start` и `/help` показывают главное меню (inline-клавиатура с разделами «Новый заказ / Входящие / Статистика / Настройки / Помощь»); неготовые разделы отвечают честным сообщением «в разработке» (callback alert); обработчики в `handlers/start.py`, клавиатура в `keyboards/main_menu.py`, регистрация через `routers/__init__.py` -> root router -> `create_dispatcher()`. Доступ обеспечен существующим `IsOwnerMiddleware` (fail closed), отдельную проверку в хендлерах не дублировали. Тесты на mock aiogram.

## Ограничения / блокеры

- Реальный запуск polling Telegram не проверялся: нет `.env` с BOT_TOKEN (секреты не трогаем). `initialize()` без токена проверен.
- `.env.example` не обновлён (OWNER_ID): попытка правки заблокирована глобальным правилом permissions (`deny edit` для `*.env.*`, совпадает с `.env.example`); обход не делался.
- Следующие блоки Stage 1 (T-5..T-7, T-9/T-10, D-021) не реализованы.

"""

if tasks_tail:
    new_tasks = new_tasks + "\n" + tasks_tail

old_journal_anchor = "### 2026-12-11 — Проверка состояния после остановки сессии"
if old_journal_anchor in prog:
    prog_before = prog[:prog.find(old_journal_anchor)]
else:
    prog_before = prog

# replace status block and prepend new journal entry
status_and_rules = r"""# PROGRESS.md

Обновлено: 2026-12-11

## Текущий статус

- **Этап:** 1 «Основа приложения» — **в работе, не завершён**. (ROADMAP.md / ARCHITECTURE.md / PROJECT_CONTEXT.md по-прежнему содержат старые статусы «этап 0 / разработка не начата» — в этой сессии не правились.)
- **Фактически готово (проверено 2026-12-11):**
  - зависимости D-002 в `backend/.venv` (aiogram 3.34.0, SQLAlchemy 2.1.10, alembic 1.20.1, pydantic 2.14.4, httpx 0.29.0, APScheduler 3.11.3, pytest 9.2.0, ruff 0.17.6);
  - **T-1 конфигурация:** `app/core/config.py` — `Settings` загружается без BOT_TOKEN, пустые `BOT_TOKEN/OWNER_ID` трактуются как None, `load_settings()`/`ConfigError` дают понятную ошибку, `require_bot_token()` для явного требования токена; `main.py` — `initialize()` (логирование + проверка БД) работает без токена, polling требует токен;
  - **T-2 доступ:** `app/telegram_bot/filters/__init__.py` (`check_owner`, `IsOwner`), `app/telegram_bot/middlewares/__init__.py` (`IsOwnerMiddleware`, fail closed), регистрация в `main.create_dispatcher()` на `dp.update.outer_middleware`;
  - **T-3 БД/миграции:** `app/core/db.py` (Base, resolve_database_url, engine с WAL+foreign_keys+busy_timeout, session factory, `session_scope`), `app/core/models.py` (`ActionLog`), `migrations/env.py` (DATABASE_URL из Settings без BOT_TOKEN, `target_metadata=Base.metadata`), `migrations/script.py.mako`, миграция `migrations/versions/9b8faec2d005_create_action_log.py`; проектная `data/hunter.db` на head (`9b8faec2d005`), read-only проверка без изменений.
  - **T-4 Telegram-интерфейс владельца:** `/start` и `/help` отвечают главным меню (inline-кнопки: Новый заказ / Входящие / Статистика / Настройки / Помощь); незавершённые разделы показывают честное сообщение «в разработке»; роутер/хендлеры зарегистрированы (`handlers/start.py` -> `routers/__init__.py` -> `create_dispatcher()`), доступ только через существующий fail-closed middleware.
- **Не завершено в Stage 1:** APScheduler запуск/остановка, health-check Ollama/DeepSeek, резервные копии, запись событий в журнал, graceful shutdown polling, D-021 диагностика Gemma как формальный критерий этапа, реальный запуск с BOT_TOKEN (секрет отсутствует).
- **Следующий шаг:** T-5 — каркас APScheduler (запуск/остановка вместе с приложением, 1 идемпотентная тестовая задача).

## Формат передачи работы между моделями

После завершения задачи модель кратко записывает сюда шесть пунктов (и при необходимости
актуализирует TASKS.md). Дублирующие документы не создавать.

1. **Что сделано** — 1–3 предложения по факту.
2. **Изменённые файлы** — список путей.
3. **Запущенные тесты** — команда запуска; если не запускались — так и написать.
4. **Результаты тестов** — число прошедших/проваленных; без выдумок.
5. **Оставшиеся проблемы** — честный список.
6. **Следующий шаг** — конкретное действие.

Правила: запись только по фактически выполненной работе; не дублировать содержимое
ARCHITECTURE.md, DECISIONS.md и ROADMAP.md.

## Правила передачи контекста между сессиями

- **Начало сессии:** читать этот файл и `TASKS.md`; `AGENTS.md` подхватывается OpenCode
  автоматически. Остальные документы — по таблице из `AGENTS.md`, только реально нужные.
- **Конец сессии:** добавить запись в «Журнал передач» по формату выше и при необходимости
  актуализировать `TASKS.md`. Незавершённое не отмечать выполненным.
- **Ключевые факты — в файлы проекта** (`PROGRESS.md`, `TASKS.md`), а не в разговоре.
  Не полагаться на память прошлой сессии: она не сохраняется.
- Не дублировать уже записанное; чужие записи не перезаписывать без необходимости.
- Общая память `D:\OpenCode\memory` — только важные решения и история проекта,
  без дублирования документов проекта.

## Журнал передач (новые записи сверху)

### 2026-12-11 — Stage 1: T-4 (/start и главное меню владельца)

1. **Что сделано:** реализован первый Telegram-интерфейс владельца: `/start` и `/help` возвращают приветствие/справку и inline-главное меню; кнопки незавершённых разделов отвечают честным alert «в разработке». Хендлеры подключены через root router; доступ не дублировался — используется существующий fail-closed `IsOwnerMiddleware`.
2. **Изменённые файлы:** `backend/app/telegram_bot/handlers/start.py` (новый), `backend/app/telegram_bot/keyboards/main_menu.py` (новый), `backend/app/telegram_bot/handlers/__init__.py`, `backend/app/telegram_bot/routers/__init__.py`, `backend/tests/test_start_handler.py` (новый), `TASKS.md`, `PROGRESS.md`.
3. **Запущенные проверки:** `python -m pytest -q`; `python -m ruff check app tests`; `python -m compileall app tests -q`; smoke-проверка импортов/`initialize()` без BOT_TOKEN/регистрации роутера и middleware (python-скрипт).
4. **Результаты:** pytest **56 passed** (4.19s); ruff **All checks passed**; compileall exit 0; smoke: `initialize_without_token=OK`, `dispatcher_subrouters=['hunter']`, `root_has_start=True`, handlers 2/2, owner middleware present.
5. **Оставшиеся проблемы:** реальный polling Telegram не запускался (нет BOT_TOKEN). Не реализованы T-5/T-6/T-7/T-9/T-10/D-021. Обработка произвольных неизвестных текстовых сообщений отдельным fallback не добавлялась (не требовалась явно; риск лишнего перехвата будущих хендлеров).
6. **Следующий шаг:** T-5 — каркас APScheduler (запуск/остановка, 1 идемпотентная задача) по D-019.

### 2026-12-11 — Stage 1: завершение T-3 (БД и миграции)

1. **Что сделано:** проверены изменения предыдущей сессии (T-2/T-3 каркас); завершены тесты T-3 (схема, WAL/FK/busy_timeout, session_scope commit/rollback/close, сохранение после reopen, миграция upgrade/current/идемпотентность/сохранение данных). Исправлены: тест закрытия сессии (проверка `in_transaction()` вместо нестабильного proxy), ruff UP017/SIM117 в `core/models.py` и тестах. Новую миграцию не создавал; историю миграций не переписывал.
2. **Изменённые файлы:** `backend/app/core/db.py`, `backend/app/core/models.py`, `backend/app/core/config.py`, `backend/app/main.py`, `backend/app/telegram_bot/filters/__init__.py`, `backend/app/telegram_bot/middlewares/__init__.py`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/9b8faec2d005_create_action_log.py`, `backend/tests/test_config.py`, `backend/tests/test_db.py`, `backend/tests/test_access.py`, `backend/tests/test_migrations.py`, `TASKS.md`, `PROGRESS.md` (в этой сессии фактически обновлялись тесты T-3, `core/models.py` и документы; остальные файлы T-1..T-3 были изменены в предыдущей сессии и проверены).
3. **Запущенные проверки:** `python -m pytest -q`; `python -m ruff check app tests`; `python -m compileall app tests -q`; `python -m alembic current` (project); `python -m alembic upgrade head` + `current` на временной БД; read-only проверка `data/hunter.db` (tables/version/count/schema/indexes/mtime/size).
4. **Результаты:** pytest **42 passed** (3.62s); ruff **All checks passed**; compileall exit 0; Alembic current (project) = `9b8faec2d005 (head)`; temp DB upgrade/current exit 0, head; project DB read-only: таблицы `action_log`, `alembic_version`, версия `9b8faec2d005`, `action_log_count=0`, схема/индекс корректны, размер/mtime не изменились.
5. **Оставшиеся проблемы:** Stage 1 не завершён (нет `/start`/меню, scheduler, health-check, backup, записи в журнал, graceful shutdown, D-021 формальные тесты). Реальный polling с Telegram не запускался (нет BOT_TOKEN в `.env`, секреты не трогаем). `.env.example` не обновлён для OWNER_ID — правка заблокирована глобальным permissions deny на `*.env.*` (обход не делался). Статусы в ROADMAP/ARCHITECTURE/PROJECT_CONTEXT устарели (не трогал).
6. **Следующий шаг:** T-4 — реализовать `/start` и главное меню владельца в `telegram_bot/handlers|routers|keyboards` с регистрацией в диспетчере и тестами.

"""

if prog_tail:
    new_prog = status_and_rules + prog_tail
else:
    new_prog = status_and_rules

(root / "TASKS.md").write_text(new_tasks, encoding="utf-8")
(root / "PROGRESS.md").write_text(new_prog, encoding="utf-8")
print("updated")
