# Bot Vizitka

Цифровая визитка бизнеса для MAX Messenger: карточка, прайс, контакты, маршрут
и заявки. Владелец настраивает визитку кнопками в чате.

## Стек

- Python 3.12+
- FastAPI
- PostgreSQL 16
- Docker Compose
- Caddy

## Возможности

Клиент:

- `/start`, «Начать» или `/help` — карточка с кнопками «Прайс», «Контакты»,
  «Как добраться», «Оставить заявку» и ссылкой на сайт.
- «Прайс» — услуги из таблицы `services`.
- «Контакты» — телефон, адрес, часы работы.
- «Как добраться» — адрес и ссылка на Яндекс Карты.
- «Оставить заявку» — имя → контакт → вопрос. Заявка сохраняется в `leads`,
  владелец получает уведомление.
- `/cancel` или «Отмена» — выход из диалога заявки.
- Неизвестная команда — сообщение со списком команд и подсказкой
  «Возможно, вы имели в виду …?».
- `/id` — показать `chat_id` и `user_id` для настройки владельца.

Владелец (только `chat_id` из `MAX_OWNER_CHAT_ID`):

- `/admin` — одно редактируемое меню: текущие значения полей, кнопки полей,
  «Прайс», «Заявки».
- Поле → бот показывает текущее значение → текст → меню обновляется,
  появляется «Сохранено». Отправьте `-`, чтобы очистить поле.
- «Назад» возвращает на уровень вверх, `/cancel` — в меню настроек.
- При входе в `/admin` кнопки визитки снимаются с сообщения карточки;
  старая кнопка визитки отвечает подсказкой и ведёт в настройки.
- Прайс: «Добавить услугу» → название → цена → описание; «Прайс и удаление» →
  список услуг → «Удалить №…» → подтверждение.
- Заявки: список последних и кнопки «Закрыть №…».
- Быстрые команды:
  `/set название|описание|адрес|телефон|сайт|часы <текст>`,
  `/price list`, `/price add Название | Цена | Описание`, `/price del <id>`,
  `/leads`, `/lead_done <id>`.
- Значения проверяются: телефон нормализуется до `+7XXXXXXXXXX`, сайт —
  только `http(s)` ссылка (иначе кнопка «Открыть сайт» не показывается),
  поля имеют лимиты длины, пустой ввод не стирает поле молча.
- `/api/max/me` закрыт тем же секретом, что и webhook.
- События и состояния диалогов старше `DATA_RETENTION_DAYS` (по умолчанию 30)
  удаляются при старте.

## Локальный запуск

```bash
docker network create proxy 2>/dev/null || true
cp .env.example .env
# Заполнить POSTGRES_PASSWORD, MAX_BOT_TOKEN и MAX_WEBHOOK_SECRET.
docker compose up --build -d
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
- `GET /healthz` — приложение и PostgreSQL.
- `GET /api/max/me` — запрос `GET /me` к MAX API.
- `POST /webhook` — приём webhook MAX с проверкой `X-Max-Bot-Api-Secret`.

## События MAX

Входящие события сохраняются в `max_updates`: тип, чат, пользователь, ID и текст
сообщения, полный JSON и время получения. Повторная доставка не создаёт дубль.

```bash
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT id, update_type, chat_id, user_id, message_id, message_text, received_at FROM max_updates ORDER BY id DESC LIMIT 5;"
```

Пользователь и база по умолчанию — `botvizitka` (или значения из `.env`).

## Проверка данных

```bash
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT name, address, phone, website, working_hours FROM businesses;"
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT id, title, price, description FROM services ORDER BY id;"
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT id, chat_id, name, contact, question, status, created_at FROM leads ORDER BY id DESC LIMIT 5;"
docker compose exec -T db psql -U botvizitka -d botvizitka -c "SELECT * FROM dialog_states;"
```

## Развёртывание

Приложение подключается к внешней Docker-сети Caddy и получает в ней имя
`bot-vizitka-app`. Локально сеть называется `proxy`.

```bash
docker inspect exali54-caddy-1 -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}}{{"\n"}}{{end}}'
```

В `.env` задайте `PROXY_NETWORK` (например, `exali54_default`), затем:

```bash
cd bot-vizitka
git pull
test -f .env || cp .env.example .env
docker compose up --build -d
docker compose ps
```

Маршрут Caddy добавляется один раз:

```bash
cd /root/exali54
grep -n 'bot-vizitka.exali54.ru' Caddyfile
```

Если маршрута нет:

```bash
cat >> Caddyfile <<'EOF'

bot-vizitka.exali54.ru {
	encode zstd gzip
	reverse_proxy bot-vizitka-app:8000
}
EOF
docker compose up -d --no-deps --force-recreate caddy
```

MAX API вызывается только через `https://platform-api2.max.ru`. Токен
передаётся в заголовке `Authorization` и хранится только в `.env`.
