from typing import Any


def keyboard(rows: list[list[dict[str, Any]]]) -> dict[str, Any]:
    return {"type": "inline_keyboard", "payload": {"buttons": rows}}


def callback(text: str, payload: str) -> dict[str, Any]:
    return {"type": "callback", "text": text, "payload": payload}


def link(text: str, url: str) -> dict[str, Any]:
    return {"type": "link", "text": text, "url": url}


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
    website = business.get("website")
    if isinstance(website, str) and website:
        rows.append([link("Открыть сайт", website)])
    return keyboard(rows)


def contacts_menu(business: dict[str, Any]) -> dict[str, Any]:
    rows: list[list[dict[str, Any]]] = []
    website = business.get("website")
    if isinstance(website, str) and website:
        rows.append([link("Открыть сайт", website)])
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
        [callback(f"Удалить №{service['id']}", f"admin:price:del:{service['id']}")]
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
        [callback(f"Закрыть №{lead['id']}", f"admin:lead:done:{lead['id']}")]
        for lead in leads
        if lead.get("status") != "done"
    ]
    rows.append([callback("Назад", "admin")])
    return keyboard(rows)
