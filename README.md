# Bot Vizitka

Цифровая визитка бизнеса для MAX Messenger.

## Стек

- Python 3.12+
- FastAPI
- PostgreSQL 16
- Docker Compose
- Caddy

## Локальный запуск

```bash
docker network create proxy 2>/dev/null || true
cp .env.example .env
# Заполнить POSTGRES_PASSWORD, MAX_BOT_TOKEN и MAX_WEBHOOK_SECRET.
docker compose up --build -d
curl http://127.0.0.1:8001/api/max/me
```

## Проверка

```bash
docker compose config
docker compose build
docker compose up -d
docker compose ps
curl -fsS http://127.0.0.1:8001/healthz
curl -fsS http://127.0.0.1:8001/api/max/me
curl -fsS https://bot-vizitka.exali54.ru/healthz
curl -fsS https://bot-vizitka.exali54.ru/api/max/me
```

## API

- `GET /` — проверка запуска приложения.
- `GET /healthz` — проверка приложения и PostgreSQL.
- `GET /api/max/me` — запрос `GET /me` к MAX API.
- `POST /webhook` — приём webhook MAX с проверкой `X-Max-Bot-Api-Secret` и сохранением события в PostgreSQL.

## События MAX

Входящие события сохраняются в таблицу `max_updates`: тип события, чат, пользователь,
ID и текст сообщения, полный JSON и время получения. Повторная доставка того же
события не создаёт дубль.

Проверка после сообщения боту в MAX:

```bash
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT id, update_type, chat_id, user_id, message_id, message_text, received_at FROM max_updates ORDER BY id DESC LIMIT 5;"
```

Пользователь и база по умолчанию — `botvizitka`. Если вы меняли `POSTGRES_USER`
или `POSTGRES_DB` в `.env`, подставьте свои значения.

## Сценарии бота

Клиент:

- `/start`, «Начать» или `/help` — карточка бизнеса с кнопками «Прайс», «Контакты»,
  «Как добраться», «Оставить заявку», ссылка на сайт (если задана).
- «Прайс» — список услуг из таблицы `services`.
- «Контакты» — телефон, адрес, часы работы.
- «Как добраться» — адрес и ссылка на Яндекс Карты.
- «Оставить заявку» — пошаговый ввод: имя → контакт → вопрос. Заявка сохраняется
  в `leads`, владелец получает уведомление в MAX.
- `/cancel` или «Отмена» — сброс диалога.
- `/id` — показать `chat_id` и `user_id` (нужно для настройки владельца).

Владелец (только для `chat_id` из `MAX_OWNER_CHAT_ID`):

- `/admin` — справка по командам.
- `/set название|описание|адрес|телефон|сайт|часы <текст>` — изменить поле визитки.
- `/price list` — показать прайс.
- `/price add Название | Цена | Описание` — добавить услугу.
- `/price del <id>` — удалить услугу.
- `/leads` — последние 5 заявок.
- `/lead_done <id>` — закрыть заявку.

Чтобы включить команды владельца, напишите боту `/id` и укажите полученный
`chat_id` в `MAX_OWNER_CHAT_ID` в `.env`, затем перезапустите приложение.

Проверка заявки:

```bash
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT id, chat_id, name, contact, question, status, created_at FROM leads ORDER BY id DESC LIMIT 5;"
```

Проверка диалогового состояния:

```bash
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT * FROM dialog_states;"
```

## Развёртывание

На сервере уже работает Caddy для `exali54.ru` и `portfolio.exali54.ru`.
Приложение подключается к той же внешней Docker-сети, что и Caddy, и получает
в ней имя `bot-vizitka-app`. Локально сеть называется `proxy`. На сервере
укажите в `.env` реальное имя сети Caddy.

Сначала уточняем имя сети Caddy:

```bash
docker inspect exali54-caddy-1 -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}}{{"\n"}}{{end}}'
```

Затем в `.env` задаём `PROXY_NETWORK=...` (например, `exali54_default`).

Запуск приложения:

```bash
cd bot-vizitka
git pull
test -f .env || cp .env.example .env
# Заполнить POSTGRES_PASSWORD, MAX_BOT_TOKEN, MAX_WEBHOOK_SECRET и PROXY_NETWORK в .env.
docker compose up --build -d
docker compose ps
curl -fsS http://127.0.0.1:8001/healthz
curl -fsS http://127.0.0.1:8001/api/max/me
```

Существующий `.env` команда не перезаписывает.

Маршрут в существующем Caddy добавляется после проверки приложения. Сначала
проверяем, есть ли он:

```bash
cd /root/exali54
grep -n 'bot-vizitka.exali54.ru' Caddyfile
```

Если маршрута нет, добавляем его:

```bash
cd /root/exali54
cat >> Caddyfile <<'EOF'

bot-vizitka.exali54.ru {
	encode zstd gzip
	reverse_proxy bot-vizitka-app:8000
}
EOF

docker compose up -d --no-deps --force-recreate caddy
```

Затем:

```bash
curl -fsS https://bot-vizitka.exali54.ru/healthz
curl -fsS https://bot-vizitka.exali54.ru/api/max/me
```

MAX API вызывается только через `https://platform-api2.max.ru`. Токен передаётся
в заголовке `Authorization` и хранится только в `.env`.
