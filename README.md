# Сервис бронирования переговорных комнат

Веб-сервис для автоматизации бронирования переговорных комнат в коворкинге.
Сотрудники просматривают доступность комнат на дату, создают и отменяют **свои**
бронирования; администраторы дополнительно могут отменять **любые** брони.

## Стек

- **Python 3.11+**, **FastAPI**
- **PostgreSQL** + **SQLAlchemy 2.0** (async, драйвер `asyncpg`)
- Аутентификация — **JWT** (OAuth2 password flow), пароли хешируются bcrypt
- **Poetry** — управление зависимостями (`pyproject.toml` + `poetry.lock`)
- **pytest** — юнит- и интеграционные тесты
- **Docker** / **docker-compose**

## Архитектура (разделение на слои)

```
app/
├── api/            # HTTP-слой: роуты + DI-зависимости (deps.py)
│   └── routes/     # auth, rooms, bookings
├── services/       # бизнес-логика (auth/room/booking)
├── repositories/   # доступ к данным (запросы к БД)
├── models/         # ORM-модели SQLAlchemy
├── schemas/        # Pydantic-схемы (валидация/сериализация)
├── core/           # конфигурация и безопасность (JWT, хеши)
├── db/             # движок, сессии, инициализация
└── main.py         # сборка приложения
```

Поток запроса: `route → service → repository → БД`. Роуты не содержат бизнес-логики,
сервисы не знают про HTTP, репозитории инкапсулируют SQL.

## Быстрый старт через Docker Compose (рекомендуется)

Поднимает приложение вместе с PostgreSQL:

```bash
docker compose up --build
```

Сервис будет доступен на `http://localhost:8000`, Swagger UI — `http://localhost:8000/docs`.

## Запуск только контейнера приложения

```bash
docker build -t booking .
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://booking:booking@host.docker.internal:5432/booking" \
  booking
```

## Локальный запуск (Poetry)

```bash
poetry install
# по умолчанию подключается к локальному PostgreSQL (см. .env.example)
cp .env.example .env
poetry run uvicorn app.main:app --reload
```

При старте таблицы создаются автоматически, и при пустой БД заполняются демо-данными
(`SEED_DEMO_DATA=true`).

## Демо-учётные записи

| Логин      | Пароль     | Роль         |
|------------|------------|--------------|
| `admin`    | `admin`    | администратор|
| `employee` | `employee` | сотрудник    |

## Конфигурация (переменные окружения)

| Переменная                     | По умолчанию                  | Описание                       |
|--------------------------------|-------------------------------|--------------------------------|
| `DATABASE_URL`                 | локальный PostgreSQL          | строка подключения (asyncpg)   |
| `SECRET_KEY`                   | dev-значение                  | секрет для подписи JWT         |
| `ALGORITHM`                    | `HS256`                       | алгоритм JWT                   |
| `ACCESS_TOKEN_EXPIRE_MINUTES`  | `30`                          | срок жизни токена              |
| `SEED_DEMO_DATA`               | `true`                        | наполнять демо-данными         |

## API

| Метод  | Путь                       | Доступ            | Описание                                  |
|--------|----------------------------|-------------------|-------------------------------------------|
| POST   | `/auth/register`           | публичный         | регистрация пользователя                  |
| POST   | `/auth/login`              | публичный         | получение JWT по логину/паролю            |
| GET    | `/auth/me`                 | авторизованный    | текущий пользователь                      |
| GET    | `/rooms`                   | авторизованный    | список комнат                             |
| POST   | `/rooms`                   | админ             | создать комнату                           |
| POST   | `/rooms/{id}/slots`        | админ             | добавить слот комнате                     |
| GET    | `/rooms/availability?date=`| авторизованный    | доступность всех комнат на дату           |
| GET    | `/bookings`                | авторизованный    | свои бронирования                         |
| POST   | `/bookings`                | авторизованный    | создать бронирование                      |
| DELETE | `/bookings/{id}`           | владелец / админ  | отменить бронь                            |

## Примеры работы (curl)

Получение токена:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -d "username=employee&password=employee" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
```

Доступность комнат на дату:

```bash
curl -s "http://localhost:8000/rooms/availability?date=2026-06-15" \
  -H "Authorization: Bearer $TOKEN"
```

```json
[
  {
    "room_id": 1,
    "room_name": "Переговорная A",
    "slots": [
      {"slot_id": 1, "start_time": "09:00:00", "end_time": "11:00:00", "is_available": true},
      {"slot_id": 2, "start_time": "11:00:00", "end_time": "13:00:00", "is_available": true}
    ]
  }
]
```

Создание брони:

```bash
curl -s -X POST http://localhost:8000/bookings \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"slot_id": 1, "booking_date": "2026-06-15"}'
```

Повторная бронь того же слота на ту же дату вернёт `409 Conflict`.
Попытка сотрудника отменить чужую бронь — `403 Forbidden`.

## Тесты

```bash
poetry run pytest
```

Тесты используют SQLite in-memory (PostgreSQL для прогона не требуется):
- **юнит-тесты** сервисного слоя — `tests/test_booking_service.py` (бизнес-правила,
  права доступа, конфликты бронирования);
- **интеграционные тесты** HTTP API — `tests/test_api.py` (аутентификация, изоляция
  данных пользователей, коды ответов, полный жизненный цикл брони).

## Ключевые решения

- **Отсутствие наложений** гарантируется на уровне БД уникальным ограничением
  `UNIQUE(slot_id, booking_date)` плюс проверкой в сервисе. Обработка `IntegrityError`
  защищает от состояния гонки.
- **Изоляция данных**: `GET /bookings` всегда фильтрует по `user_id` из токена;
  отмена чужой брони запрещена для роли `employee`.
- **JWT** с ограниченным сроком жизни; в payload хранятся `sub` (логин) и `role`.
```
