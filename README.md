# Driver Monitoring System

Веб-система мониторинга состояния водителя. Система получает кадры с камеры, оценивает положение головы, закрытие глаз и зевоту, рассчитывает показатели усталости и сохраняет результаты сессий для последующего анализа.

## Состав проекта

- `backend/` --- FastAPI, обработка кадров, PostgreSQL и ClickHouse;
- `frontend/` --- React, TypeScript и Vite;
- `clickhouse/` --- схема хранилища временных рядов;
- `nginx/` --- обратный прокси для веб-интерфейса, REST API и WebSocket;
- `docker-compose.yml` --- локальный запуск всех сервисов.

## Требования

- Docker Engine 20.10 или новее;
- Docker Compose 2;
- браузер с поддержкой WebRTC и доступом к камере.

Для запуска компонентов без Docker потребуются Python 3.11 и Node.js 18.

## Быстрый запуск

1. Подготовьте конфигурацию:

   ```bash
   cp .env.example .env
   openssl rand -hex 32
   ```

   Запишите полученное значение в `SECRET_KEY` внутри `.env`. Для внешнего окружения также замените пароли PostgreSQL и ClickHouse.

2. Соберите и запустите сервисы:

   ```bash
   docker compose up --build -d
   ```

3. Примените миграции PostgreSQL:

   ```bash
   docker compose exec backend alembic upgrade head
   ```

4. Проверьте сервисы:

   ```bash
   docker compose ps
   curl http://localhost:8000/health
   ```

После запуска доступны:

- веб-интерфейс через Nginx --- <http://localhost:81>;
- frontend напрямую --- <http://localhost:5173>;
- OpenAPI UI --- <http://localhost:8000/docs>;
- backend --- <http://localhost:8000>.

## Локальная разработка

### Backend

Запустите PostgreSQL, Redis и ClickHouse:

```bash
docker compose up -d postgres redis clickhouse
```

Затем настройте Python-окружение:

```bash
cd backend
cp .env.example .env
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Vite перенаправляет запросы `/api` на backend по адресу `http://localhost:8000`. Значение `VITE_API_URL` можно задать явно в `frontend/.env`.

## Проверки

```bash
cd backend
pytest
```

```bash
cd frontend
npm run build
```

```bash
docker compose config --quiet
```

## Документация

- [API](docs/API.md)
- [Развёртывание](docs/DEPLOYMENT.md)
- [Руководство пользователя](docs/USER_MANUAL.md)
