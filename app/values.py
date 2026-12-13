from typing import Any


def as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    return value if isinstance(value, int) else None


def as_text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


QUOTE_PAIRS = (('"', '"'), ("'", "'"), ("«", "»"), ("“", "”"))


def unquote(value: str) -> str:
    text = value.strip()
    for start, end in QUOTE_PAIRS:
        if len(text) >= 2 and text.startswith(start) and text.endswith(end):
            return unquote(text[1:-1])
    return text


def resolve_chat_id(update: dict[str, Any]) -> int | None:
    direct = as_int(update.get("chat_id"))
    if direct is not None:
        return direct
    callback = as_dict(update.get("callback"))
    for container in (update, callback):
        recipient = as_dict(as_dict(container.get("message")).get("recipient"))
        chat_id = as_int(recipient.get("chat_id"))
        if chat_id is not None:
            return chat_id
    return None
