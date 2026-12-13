from app.values import normalize_phone, safe_url, unquote

FIELD_LIMITS = {
    "name": 100,
    "description": 500,
    "address": 200,
    "phone": 32,
    "website": 200,
    "working_hours": 100,
}

PHONE_HINT = "Телефон должен быть в виде +7 900 000-00-00."
SITE_HINT = "Сайт — ссылка, например example.com или https://example.com."
EMPTY_HINT = "Отправьте значение текстом или -, чтобы очистить поле."
NAME_EMPTY = "Название не может быть пустым."
TEXT_HINT = "Значение содержит недопустимые символы."


def prepare(field: str, raw: str) -> tuple[str | None, str | None]:
    value = unquote(raw)
    if not value:
        return None, NAME_EMPTY if field == "name" else EMPTY_HINT

    limit = FIELD_LIMITS.get(field)
    if limit is not None and len(value) > limit:
        return None, f"Слишком длинное значение, максимум {limit} символов."

    if field == "phone":
        phone = normalize_phone(value)
        if phone is None:
            return None, PHONE_HINT
        return phone, None
    if field == "website":
        url = safe_url(value)
        if url is None:
            return None, SITE_HINT
        return url, None
    if field == "working_hours" and any(char < " " for char in value):
        return None, TEXT_HINT

    return value, None
