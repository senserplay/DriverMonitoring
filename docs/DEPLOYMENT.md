# Развёртывание

## Конфигурация

Создайте `.env` из примера в корне проекта:

```bash
cp .env.example .env
```

Перед запуском во внешнем окружении обязательно задайте:

- случайный `SECRET_KEY`;
- уникальные пароли `POSTGRES_PASSWORD` и `CLICKHOUSE_PASSWORD`;
- `ENVIRONMENT=production`;
- публичный адрес в `BACKEND_CORS_ORIGINS`, если frontend и backend работают на разных origin.

Файлы `.env` исключены из Git. В репозиторий помещаются только примеры без рабочих секретов.

## Запуск через Docker Compose

```bash
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose ps
```

По умолчанию открываются следующие порты:

| Сервис | Порт хоста |
|---|---:|
| PostgreSQL | `5432` |
| Redis | `6379` |
| ClickHouse HTTP | `8123` |
| ClickHouse native | `9000` |
| Backend | `8000` |
| Frontend | `5173` |
| Nginx | `81` |

Порт Nginx можно изменить переменной `NGINX_HTTP_PORT`.

## Проверка

```bash
curl http://localhost:8000/health
curl http://localhost:81/health
docker compose logs --tail=100 backend
```

Ожидаемый ответ `/health`:

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development"
}
```

Проверьте миграции:

```bash
docker compose exec backend alembic current
```

## Обновление

```bash
docker compose build backend frontend nginx
docker compose up -d
docker compose exec backend alembic upgrade head
```

Перед обновлением базы данных создайте резервную копию PostgreSQL и ClickHouse.

## Размещение за внешним Nginx

`nginx/monitoring.abelyanin.ru.conf` содержит пример конфигурации виртуального хоста. Перед использованием проверьте домен, путь к статическим файлам и адрес backend.

Статическую сборку frontend можно получить командой:

```bash
cd frontend
npm ci
VITE_API_URL=https://monitoring.abelyanin.ru npm run build
```

Каталог `frontend/dist` следует разместить в пути, указанном директивой `root` внешнего Nginx. Backend должен слушать адрес, заданный в `upstream driver_monitoring_backend`. TLS-сертификат и перенаправление HTTP на HTTPS настраиваются на внешнем прокси.

## Остановка и данные

Остановка контейнеров без удаления данных:

```bash
docker compose down
```

Именованные тома `postgres_data`, `redis_data` и `clickhouse_data` сохраняются. Команду удаления томов следует применять только при намеренной полной очистке окружения.
