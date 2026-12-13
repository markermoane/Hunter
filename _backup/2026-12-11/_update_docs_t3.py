from pathlib import Path

root = Path(r"D:\Projects\HunterAI")
tasks = (root / "TASKS.md").read_text(encoding="utf-8")
prog = (root / "PROGRESS.md").read_text(encoding="utf-8")

tasks_tail = tasks[tasks.find("## Критерии проверки"):] if "## Критерии проверки" in tasks else ""
prog_tail = prog[prog.find("### 2026-12-10 — тест Gemma 4 E2B: подозрительный денежный перевод"):] if "### 2026-12-10 — тест Gemma 4 E2B: подозрительный денежный перевод" in prog else ""

new_tasks = r"""# TASKS.md

Обновлено: 2026-12-11

## Текущие задачи (Stage 1)

1. **[T-4] Первый обработчик бота** — `/start` + главное меню, регистрация хендлеров (критерий этапа 1: бот отвечает владельцу). Зависит от T-2 (сделано).
2. **[T-5] Планировщик APScheduler** — каркас запуска/остановки в `main`, минимум 1 идемпотентная тестовая задача (D-019, критерий этапа 1).
3. **[T-6] Health-check Ollama/DeepSeek при старте** — GET `/api/tags`, лог; DeepSeek только при наличии ключа.
4. **[T-7] Резервные копии и журнал действий** — минимальный backup SQLite, запись в `action_log` (таблица уже есть).
5. **[T-9] Инициализация приложения** — `setup_logging()` уже вызывается в `initialize()`; проверить graceful shutdown / обработку ошибок polling (безопасно, без токена).
6. **[T-10] Доработка конфига под ARCHITECTURE §7.2/§8.3** — OWNER_ID уже есть; остаются `OLLAMA_NUM_CTX/KEEP_ALIVE/TIMEOUT`, TZ и поля DeepSeek по мере этапа 3.
7. **[D-021] Тесты-диагностика Gemma 4 E2B** — JSON/извлечение/анализ/время ответа (ручные замеры уже частично есть; оформить как проверяемый сценарий этапа 1).

## Выполнено (фактически)

- **T-1 (2026-12-11):** конфигурация/запуск — `Settings` загружается без BOT_TOKEN, пустые значения = None, `load_settings()` даёт понятную `ConfigError`, `require_bot_token()` для явного требования токена; `main.py` — `initialize()` (логирование + проверка БД) работает без токена, polling требует токен.
- **T-2 (2026-12-11):** безопасность владельца — единый `check_owner` (fail closed), `IsOwner`/`IsOwnerMiddleware` берут `owner_id` из `Settings`, middleware зарегистрирован на `dp.update.outer_middleware` в `create_dispatcher`; тесты доступа.
- **T-3 (2026-12-11):** БД/миграции — `core/db.py` (Base, resolve_database_url, engine с WAL+foreign_keys+busy_timeout, session factory, `session_scope`), модель `ActionLog`, `migrations/env.py` читает `DATABASE_URL` без требования BOT_TOKEN и имеет `target_metadata`; создана и применена миграция `9b8faec2d005_create_action_log` (временная и проектная БД на head); тесты БД/миграций.

## Ограничения / блокеры

- Реальный запуск polling Telegram не проверялся: нет `.env` с BOT_TOKEN (секреты не трогаем). `initialize()` без токена проверен.
- `.env.example` не обновлён (OWNER_ID): попытка правки заблокирована глобальным правилом permissions (`deny edit` для `*.env.*`, совпадает с `.env.example`); обход не делался.
- Следующие блоки Stage 1 (T-4..T-7, D-021) не реализованы.

"""

if tasks_tail:
    new_tasks = new_tasks + "\n" + tasks_tail

new_prog = r"""# PROGRESS.md

Обновлено: 2026-12-11

## Текущий статус

- **Этап:** 1 «Основа приложения» — **в работе, не завершён**. (ROADMAP.md / ARCHITECTURE.md / PROJECT_CONTEXT.md по-прежнему содержат старые статусы «этап 0 / разработка не начата» — в этой сессии не правились.)
- **Фактически готово (проверено 2026-12-11):**
  - зависимости D-002 в `backend/.venv` (aiogram 3.34.0, SQLAlchemy 2.1.10, alembic 1.20.1, pydantic 2.14.4, httpx 0.29.0, APScheduler 3.11.3, pytest 9.2.0, ruff 0.17.6);
  - **T-1 конфигурация:** `app/core/config.py` — `Settings` загружается без BOT_TOKEN, пустые `BOT_TOKEN/OWNER_ID` трактуются как None, `load_settings()`/`ConfigError` дают понятную ошибку, `require_bot_token()` для явного требования токена; `main.py` — `initialize()` (логирование + проверка БД) работает без токена, polling требует токен;
  - **T-2 доступ:** `app/telegram_bot/filters/__init__.py` (`check_owner`, `IsOwner`), `app/telegram_bot/middlewares/__init__.py` (`IsOwnerMiddleware`, fail closed), регистрация в `main.create_dispatcher()` на `dp.update.outer_middleware`;
  - **T-3 БД/миграции:** `app/core/db.py` (Base, resolve_database_url, engine с WAL+foreign_keys+busy_timeout, session factory, `session_scope`), `app/core/models.py` (`ActionLog`), `migrations/env.py` (DATABASE_URL из Settings без BOT_TOKEN, `target_metadata=Base.metadata`), `migrations/script.py.mako`, миграция `migrations/versions/9b8faec2d005_create_action_log.py`;
  - проектная БД `data/hunter.db` приведена к head (read-only проверка: размер 20480, mtime не менялся, таблицы `action_log`+`alembic_version`, версия `9b8faec2d005`, счётчик записей 0).
- **Не завершено в Stage 1:** `/start`+меню/хендлеры, APScheduler запуск/остановка, health-check Ollama/DeepSeek, резервные копии, запись в журнал, graceful shutdown polling, D-021 диагностика Gemma как формальный критерий этапа, реальный запуск с BOT_TOKEN (секрет отсутствует).
- **Следующий шаг:** T-4 — первый рабочий обработчик `/start` и главное меню владельца (после T-2).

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

### 2026-12-11 — Stage 1: завершение T-3 (БД и миграции)

1. **Что сделано:** проверены изменения предыдущей сессии (T-2/T-3 каркас); завершены тесты T-3 (схема, WAL/FK/busy_timeout, session_scope commit/rollback/close, сохранение после reopen, миграция upgrade/current/идемпотентность/сохранение данных). Исправлены: тест закрытия сессии (проверка `in_transaction()` вместо нестабильного proxy), ruff UP017/SIM117 в `core/models.py` и тестах. Новую миграцию не создавал; историю миграций не переписывал.
2. **Изменённые файлы:** `backend/app/core/db.py`, `backend/app/core/models.py`, `backend/app/core/config.py`, `backend/app/main.py`, `backend/app/telegram_bot/filters/__init__.py`, `backend/app/telegram_bot/middlewares/__init__.py`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/9b8faec2d005_create_action_log.py`, `backend/tests/test_config.py`, `backend/tests/test_db.py`, `backend/tests/test_access.py`, `backend/tests/test_migrations.py`, `TASKS.md`, `PROGRESS.md` (в этой сессии фактически обновлялись тесты T-3, `core/models.py` и документы; остальные файлы T-1..T-3 были изменены в предыдущей сессии и проверены).
3. **Запущенные проверки:** `python -m pytest -q`; `python -m ruff check app tests`; `python -m compileall app tests -q`; `python -m alembic current` (project); `python -m alembic upgrade head` + `current` на временной БД; read-only проверка `data/hunter.db` (tables/version/count/schema/indexes/mtime/size).
4. **Результаты:** pytest **42 passed** (3.62s); ruff **All checks passed**; compileall exit 0; Alembic current (project) = `9b8faec2d005 (head)`; temp DB upgrade/current exit 0, head; project DB read-only: таблицы `action_log`, `alembic_version`, версия `9b8faec2d005`, `action_log_count=0`, схема/индекс корректны, размер/mtime не изменились.
5. **Оставшиеся проблемы:** Stage 1 не завершён (нет `/start`/меню, scheduler, health-check, backup, записи в журнал, graceful shutdown, D-021 формальные тесты). Реальный polling с Telegram не запускался (нет BOT_TOKEN в `.env`, секреты не трогаем). `.env.example` не обновлён для OWNER_ID — правка заблокирована глобальным permissions deny на `*.env.*` (обход не делался). Статусы в ROADMAP/ARCHITECTURE/PROJECT_CONTEXT устарели (не трогал).
6. **Следующий шаг:** T-4 — реализовать `/start` и главное меню владельца в `telegram_bot/handlers|routers|keyboards` с регистрацией в диспетчере и тестами.

### 2026-12-11 — Проверка состояния после остановки сессии

1. **Что сделано:** проверено фактическое состояние проекта после остановки предыдущей
   сессии; статус раздела «Текущий статус» приведён к фактам (этап 1 начат, не завершён);
   исправлена ложная запись предыдущего входа («`TASKS.md` актуализирован» — та сессия
   `TASKS.md` не обновляла); добавлены «Правила передачи контекста между сессиями».
2. **Изменённые файлы:** `PROGRESS.md`.
3. **Запущенные тесты:** `python -m pytest -q` в `backend/`.
4. **Результаты тестов:** 5 passed, 11.50s, exit 0.
5. **Оставшиеся проблемы:** статусы в ROADMAP/ARCHITECTURE/PROJECT_CONTEXT не отражают
   наличие кода; `TASKS.md` в этой сессии не обновлялся (по указанию пользователя —
   объём только `PROGRESS.md`); `.opencode/opencode.json` изменялся другими сессиями
   (buffer 15%, плагины dcp/context7) — по указанию пользователя compaction не трогался.
6. **Следующий шаг:** продолжение этапа 1 по ROADMAP — по указанию пользователя.

### 2026-12-10 — Система экономии токенов OpenCode

1. **Что сделано:** создан `AGENTS.md` проекта (постоянные инструкции, правила чтения
   документации, правила экономии контекста); создан `.opencode/opencode.json` с compaction
   (auto, keep 15000, buffer 20%, background — позже другими сессиями изменён на buffer 15%
   и дополнен плагинами); добавлен формат передачи работы (этот файл).
   **`TASKS.md` в той сессии не обновлялся** — запись исправлена 2026-12-11.
2. **Изменённые файлы:** `AGENTS.md` (создан), `.opencode/opencode.json` (создан),
   `PROGRESS.md`.
3. **Запущенные проверки:** `opencode-cli --version`; `python -m pytest --version` в `.venv`;
   синтаксис JSON нового конфига; подхват `AGENTS.md` OpenCode.
4. **Результаты проверок:** версия OpenCode v2.5.1; тогда pytest не был установлен
   («No module named pytest», код 1) — тестов не было; JSON конфига валиден; `AGENTS.md`
   подхвачен (зафиксировано инструкцией сессии).
5. **Оставшиеся проблемы:** на тот момент код отсутствовал; глобальная конфигурация
   OpenCode не изменялась.
6. **Следующий шаг:** этап 1 по ROADMAP — после разрешения пользователя.

## Принятые решения

- Решения проекта (D-001…D-022) — в `DECISIONS.md`; здесь не дублируются.

"""

if prog_tail:
    new_prog = new_prog + prog_tail

(root / "TASKS.md").write_text(new_tasks, encoding="utf-8")
(root / "PROGRESS.md").write_text(new_prog, encoding="utf-8")
print("updated")
