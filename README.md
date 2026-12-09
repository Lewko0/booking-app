# Система бронирования переговорных комнат

Учебный клиент-серверный прототип: REST API на Flask + SQLite и веб-интерфейс на чистом HTML/CSS/JS.

## Запуск в PyCharm (macOS)

1. Откройте папку проекта в PyCharm: `File → Open`.
2. Создайте интерпретатор: `PyCharm → Settings → Project → Python Interpreter → Add Interpreter → Virtualenv`.
3. В терминале PyCharm: `pip install -r requirements.txt`.
4. Заполните БД демо-данными: `python seed.py` (пересоздать: `python seed.py --reset`).
5. Запустите сервер: `python run.py` и откройте http://127.0.0.1:8000.
   Порт 8000, потому что 5000 на macOS занят AirPlay Receiver.

Демо-аккаунты:

| Роль | Email | Пароль |
|---|---|---|
| Администратор | admin@office.local | admin123 |
| Сотрудник | anna@office.local | user123 |
| Сотрудник | ivan@office.local | user123 |

## Тесты

```
python -m pytest -v
```

## Docker

```
docker compose up --build
```

## Архитектура

Слоистая (layered) архитектура, зависимости направлены только вниз:

```
static/ (браузер)  →  controllers (HTTP)  →  services (бизнес-правила)  →  repositories (SQL)  →  SQLite
```

| Каталог | Назначение |
|---|---|
| `app/controllers/` | маршруты Flask, разбор запроса, ответы JSON |
| `app/services/` | правила бронирования, права доступа, проверка пересечений |
| `app/repositories/` | SQL-запросы и транзакции |
| `app/container.py` | ручная сборка зависимостей (DI) |
| `app/security.py` | PBKDF2, JWT, декораторы `login_required` / `admin_required` |
| `app/errors.py` | единая модель ошибок `{"error": {code, message, field}}` |
| `app/logging_setup.py` | журнал запросов в консоль |
| `static/` | интерфейс (SPA без фреймворков) |
| `tests/` | автотесты pytest |

Описание всех эндпоинтов: [docs/api.md](docs/api.md).

## Переменные окружения

| Переменная | По умолчанию | Смысл |
|---|---|---|
| `BOOKING_DB` | `booking.db` в корне проекта | путь к файлу SQLite |
| `BOOKING_SECRET` | dev-значение | ключ подписи JWT (в продакшене заменить) |
| `BOOKING_JWT_HOURS` | `8` | срок жизни токена |
| `BOOKING_LOG_LEVEL` | `INFO` | уровень логирования |
| `PORT` | `8000` | порт сервера |
