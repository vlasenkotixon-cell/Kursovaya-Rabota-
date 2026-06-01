# Курсовой проект: гибридный backend на Django и Starlette

Проект демонстрирует гибридный backend:
- **Django**: админка, ORM, управление данными
- **Starlette**: асинхронный JSON API
- **PostgreSQL**: общая база данных для обоих сервисов

## Структура

- `backend/django_app` — часть Django (админка и модели)
- `backend/starlette_api` — часть Starlette (асинхронный CRUD API + JWT)
- `infrastructure` — Dockerfile и инфраструктурные файлы
- `docs` — материалы курсовой

## Сущности

- `Category`: категория постов
- `Post`: публикация (`title`, `content`, `category`, `author`, `status`)
- `User`: встроенная модель Django

## API (Starlette)

- `GET /health`
- `POST /auth/token`
- `GET /items`
- `GET /items/{id}`
- `POST /items` (JWT)
- `PUT /items/{id}` (JWT)
- `DELETE /items/{id}` (JWT)
- `GET /async-demo`

## Быстрый запуск через Docker

1. Скопируйте `.env.example` в `.env`:

```bash
cp .env.example .env
```

2. Поднимите контейнеры:

```bash
docker compose up --build -d
```

3. Создайте суперпользователя Django:

```bash
docker compose exec django python backend/django_app/manage.py createsuperuser
```

4. Откройте:
- Django admin: `http://localhost:18000/admin/`
- Starlette API: `http://localhost:18001/health`

## Локальный запуск без Docker

Требуется PostgreSQL и переменные окружения из `.env.example`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python backend/django_app/manage.py migrate
python backend/django_app/manage.py createsuperuser
python backend/django_app/manage.py runserver 0.0.0.0:8000
python backend/starlette_api/run.py
```

## Пример JWT-потока

1. Получение токена:

```bash
curl -X POST http://localhost:18001/auth/token   -H "Content-Type: application/json"   -d '{"username":"admin","password":"admin-password"}'
```

2. Создание записи:

```bash
curl -X POST http://localhost:18001/items   -H "Authorization: Bearer <TOKEN>"   -H "Content-Type: application/json"   -d '{"title":"Первый пост","slug":"pervyi-post","content":"Текст","category_id":1,"status":"draft"}'
```

## Демонстрация асинхронности

`GET /async-demo` выполняет параллельные агрегирующие запросы через `asyncio.gather`.
Это демонстрирует неблокирующую обработку запросов в Starlette.
