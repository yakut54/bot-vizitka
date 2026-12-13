from typing import Any

from app.values import clip, safe_url

BUTTON_MAX = 60


def keyboard(rows: list[list[dict[str, Any]]]) -> dict[str, Any]:
    return {"type": "inline_keyboard", "payload": {"buttons": rows}}


def callback(text: str, payload: str) -> dict[str, Any]:
    return {"type": "callback", "text": clip(text, BUTTON_MAX), "payload": payload}


def link(text: str, url: str) -> dict[str, Any]:
    return {"type": "link", "text": clip(text, BUTTON_MAX), "url": safe_url(url) or ""}


def business_link(business: dict[str, Any]) -> list[dict[str, Any]]:
    raw = business.get("website")
    website = safe_url(raw) if isinstance(raw, str) else None
    if not website:
        return []
    return [link("Открыть сайт", website)]


def cancel_menu() -> dict[str, Any]:
    return keyboard([[callback("Отмена", "cancel")]])


def stale_menu() -> dict[str, Any]:
    return keyboard([[callback("Открыть настройки", "admin")]])


def back_menu(payload: str = "back") -> dict[str, Any]:
    return keyboard([[callback("Назад", payload)]])


def client_menu(business: dict[str, Any]) -> dict[str, Any]:
    rows = [
        [callback("Прайс", "price"), callback("Контакты", "contacts")],
        [callback("Как добраться", "route"), callback("Оставить заявку", "lead")],
    ]
    site = business_link(business)
    if site:
        rows.append(site)
    return keyboard(rows)


def contacts_menu(business: dict[str, Any]) -> dict[str, Any]:
    rows: list[list[dict[str, Any]]] = []
    site = business_link(business)
    if site:
        rows.append(site)
    rows.append([callback("Назад", "back")])
    return keyboard(rows)


def admin_menu() -> dict[str, Any]:
    return keyboard(
        [
            [
                callback("Название", "admin:field:name"),
                callback("Телефон", "admin:field:phone"),
            ],
            [
                callback("Адрес", "admin:field:address"),
                callback("Часы", "admin:field:working_hours"),
            ],
            [
                callback("Сайт", "admin:field:website"),
                callback("Описание", "admin:field:description"),
            ],
            [
                callback("Прайс", "admin:price"),
                callback("Заявки", "admin:leads"),
            ],
            [callback("Готово", "admin:exit")],
        ]
    )


def price_menu() -> dict[str, Any]:
    return keyboard(
        [
            [callback("Добавить услугу", "admin:price:add")],
            [callback("Прайс и удаление", "admin:price:list")],
            [callback("Назад", "admin:price:back")],
        ]
    )


def price_list_menu(services: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [
        [callback(f"Удалить №{service.get('id', 0)}", f"admin:price:del:{service.get('id', 0)}")]
        for service in services
    ]
    rows.append([callback("Назад", "admin:price")])
    return keyboard(rows)


def confirm_delete_menu(service_id: int) -> dict[str, Any]:
    return keyboard(
        [
            [
                callback("Удалить", f"admin:price:delok:{service_id}"),
                callback("Отмена", "admin:price:list"),
            ],
        ]
    )


def leads_menu(leads: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [
        [callback(f"Закрыть №{lead.get('id', 0)}", f"admin:lead:done:{lead.get('id', 0)}")]
        for lead in leads
        if lead.get("status") != "done"
    ]
    rows.append([callback("Назад", "admin")])
    return keyboard(rows)
