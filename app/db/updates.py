import json
from typing import Any

from app.db.base import PoolProvider
from app.db.schema import INSERT_SQL
from app.values import as_dict, as_int, as_text, resolve_chat_id


class UpdatesMixin(PoolProvider):
    async def save_update(self, update: dict[str, Any]) -> bool:
        pool = self._require_pool()

        update_type = as_text(update.get("update_type"))
        if not update_type:
            raise ValueError("update_type is required")

        message = as_dict(update.get("message"))
        body = as_dict(message.get("body"))
        callback = as_dict(update.get("callback"))
        user = (
            as_dict(update.get("user"))
            or as_dict(callback.get("user"))
            or as_dict(message.get("sender"))
        )

        result = await pool.execute(
            INSERT_SQL,
            update_type,
            as_int(update.get("timestamp")),
            resolve_chat_id(update),
            as_int(user.get("user_id")),
            as_text(body.get("mid")),
            as_text(body.get("text")),
            json.dumps(update, ensure_ascii=False),
        )
        return bool(result.rsplit(" ", 1)[-1] == "1")
