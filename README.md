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
- `POST /webhook` — приём webhook MAX с проверкой `X-Max-Bot-Api-Secret`.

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
