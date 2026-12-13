"""Обновление webhook-подписки MAX на endpoint бота bot-vizitka.

Запуск на сервере из каталога проекта:

    docker compose exec -T app python - < scripts/update_max_subscription.py

Скрипт читает MAX_BOT_TOKEN и MAX_WEBHOOK_SECRET из окружения контейнера,
пересоздаёт единственную подписку на нужный URL и проверяет результат.
"""

import json
import os
import sys

import httpx

BASE_URL = "https://platform-api2.max.ru"
WEBHOOK_URL = "https://bot-vizitka.exali54.ru/webhook"
UPDATE_TYPES = ["bot_started", "message_created", "message_callback"]


def main() -> int:
    headers = {"Authorization": os.environ["MAX_BOT_TOKEN"]}
    payload = {
        "url": WEBHOOK_URL,
        "update_types": UPDATE_TYPES,
        "secret": os.environ["MAX_WEBHOOK_SECRET"],
    }

    with httpx.Client(base_url=BASE_URL, headers=headers, timeout=20) as client:
        before = client.get("/subscriptions")
        before.raise_for_status()
        before_items = before.json().get("subscriptions") or []
        print("BEFORE:", json.dumps(before_items, ensure_ascii=False))

        if any(item.get("url") == WEBHOOK_URL for item in before_items):
            deleted = client.delete("/subscriptions", params={"url": WEBHOOK_URL})
            print("DELETE:", deleted.status_code, deleted.text)

        created = client.post("/subscriptions", json=payload)
        print("POST:", created.status_code, created.text)

        if created.status_code != 200:
            print("RESULT: CHECK REQUIRED")
            return 1

        after = client.get("/subscriptions")
        after.raise_for_status()
        subscriptions = after.json().get("subscriptions") or []
        print("AFTER:", json.dumps(subscriptions, ensure_ascii=False))

        targets = [item for item in subscriptions if item.get("url") == WEBHOOK_URL]
        others = [
            item.get("url") for item in subscriptions if item.get("url") != WEBHOOK_URL
        ]
        target_types = sorted(targets[0].get("update_types") or []) if targets else None

        print("TARGET_COUNT:", len(targets))
        print("TARGET_TYPES:", json.dumps(target_types, ensure_ascii=False))
        print("OTHER_URLS:", json.dumps(others, ensure_ascii=False))

        ok = len(targets) == 1 and target_types == sorted(UPDATE_TYPES) and not others
        print("RESULT:", "OK" if ok else "CHECK REQUIRED")
        return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
