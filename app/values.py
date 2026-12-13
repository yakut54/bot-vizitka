import re
from typing import Any
from urllib.parse import urlparse

MAX_TEXT = 3900


def as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    return value if isinstance(value, int) else None


def as_text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def clip(text: str, limit: int) -> str:
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: max(limit - 1, 0)] + "…"


QUOTE_PAIRS = (('"', '"'), ("'", "'"), ("«", "»"), ("“", "”"))


def unquote(value: str) -> str:
    text = value.strip()
    for start, end in QUOTE_PAIRS:
        if len(text) >= 2 and text.startswith(start) and text.endswith(end):
            return unquote(text[1:-1])
    return text


def normalize_phone(value: str) -> str | None:
    text = value.strip()
    digits = "".join(char for char in text if char.isdigit())
    if len(digits) == 10:
        return f"+7{digits}"
    if len(digits) == 11 and digits[0] in {"7", "8"}:
        return f"+7{digits[1:]}"
    return None


SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*:")
HTTP_SCHEME = re.compile(r"^https?://", re.IGNORECASE)


def safe_url(value: str) -> str | None:
    text = value.strip()
    if not text or any(char.isspace() for char in text):
        return None
    if SCHEME.match(text):
        if not HTTP_SCHEME.match(text):
            return None
        candidate = text
    else:
        candidate = f"https://{text}"
    try:
        parsed = urlparse(candidate)
        if parsed.port is None and ":" in parsed.netloc:
            return None
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return candidate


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
