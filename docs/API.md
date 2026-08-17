# API

Backend предоставляет REST API с базовым префиксом `/api/v1` и WebSocket для передачи кадров в реальном времени. Интерактивная схема доступна по `/docs`, альтернативное представление --- по `/redoc`, OpenAPI JSON --- по `/api/v1/openapi.json`.

## Аутентификация

После входа защищённые REST-запросы должны содержать заголовок:

```http
Authorization: Bearer <access_token>
```

Регистрация:

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "driver@example.com",
  "password": "secure-password",
  "full_name": "Driver"
}
```

Вход:

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "driver@example.com",
  "password": "secure-password"
}
```

Ответ содержит `access_token`, `refresh_token` и `token_type`. Новый набор токенов выдаёт `POST /api/v1/auth/refresh` с полем `refresh_token`.

## Маршруты

### Состояние сервиса

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/health` | Проверка доступности backend |

### Пользователи

| Метод | Путь | Доступ |
|---|---|---|
| `GET` | `/api/v1/users/me` | Текущий пользователь |
| `PUT` | `/api/v1/users/me` | Текущий пользователь |
| `GET` | `/api/v1/users/` | Роль `admin` |
| `GET` | `/api/v1/users/{user_id}` | Роль `admin` |
| `PUT` | `/api/v1/users/{user_id}` | Роль `admin` |
| `DELETE` | `/api/v1/users/{user_id}` | Роль `owner` |

### Сессии мониторинга

| Метод | Путь | Назначение |
|---|---|---|
| `POST` | `/api/v1/driver-monitoring/sessions` | Начать сессию |
| `GET` | `/api/v1/driver-monitoring/sessions` | Получить сессии пользователя |
| `GET` | `/api/v1/driver-monitoring/sessions/{session_id}` | Получить сессию |
| `POST` | `/api/v1/driver-monitoring/sessions/{session_id}/end` | Завершить сессию |
| `POST` | `/api/v1/driver-monitoring/sessions/{session_id}/calibrate` | Задать базовое положение головы |
| `POST` | `/api/v1/driver-monitoring/sessions/{session_id}/frame` | Обработать кадр |
| `WS` | `/api/v1/driver-monitoring/sessions/{session_id}/ws` | Потоковая обработка кадров |

Тело запроса к `calibrate` и `frame`:

```json
{
  "frame_data": "data:image/jpeg;base64,..."
}
```

Кадр можно передавать как строку Base64 с Data URL или без него. Ответ `frame` содержит состояние водителя, метрики усталости, признак срабатывания предупреждения и, при наличии, размеченный кадр.

WebSocket принимает сообщения следующего вида:

```json
{
  "type": "frame",
  "data": {
    "frame_data": "data:image/jpeg;base64,..."
  }
}
```

Для проверки соединения можно передать сообщение с типом `ping`. Сервер отвечает сообщениями `connected`, `analysis`, `alert`, `pong` или `error`.

### Аналитика

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/v1/analytics/dashboard` | Сводные метрики пользователя |
| `GET` | `/api/v1/analytics/sessions/{session_id}` | Метрики выбранной сессии |

`dashboard` принимает необязательные параметры `from_date` и `to_date` в формате ISO 8601.

## Коды ответов

- `200` --- запрос выполнен;
- `201` --- сессия или пользователь создан;
- `204` --- пользователь удалён;
- `400` --- некорректные данные или состояние операции;
- `401` --- отсутствует или недействителен токен;
- `403` --- недостаточно прав;
- `404` --- объект не найден;
- `422` --- тело или параметры запроса не прошли проверку.

Актуальные структуры запросов и ответов следует брать из OpenAPI UI работающего экземпляра backend.
