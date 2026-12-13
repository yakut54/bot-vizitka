import json
from typing import Any

from app.db.base import PoolProvider


class LeadsMixin(PoolProvider):
    async def create_lead(
        self,
        chat_id: int,
        user_id: int | None,
        name: str,
        contact: str,
        question: str,
    ) -> int:
        lead_id = await self._require_pool().fetchval(
            "INSERT INTO leads (chat_id, user_id, name, contact, question) "
            "VALUES ($1, $2, $3, $4, $5) RETURNING id",
            chat_id,
            user_id,
            name,
            contact,
            question,
        )
        return int(lead_id)

    async def list_leads(self, limit: int = 5) -> list[dict[str, Any]]:
        rows = await self._require_pool().fetch(
            "SELECT id, chat_id, name, contact, question, status, created_at "
            "FROM leads ORDER BY id DESC LIMIT $1",
            limit,
        )
        return [dict(row) for row in rows]

    async def close_lead(self, lead_id: int) -> bool:
        result = await self._require_pool().execute(
            "UPDATE leads SET status = 'done' WHERE id = $1 AND status <> 'done'",
            lead_id,
        )
        return bool(result.endswith("1"))


class StatesMixin(PoolProvider):
    async def get_state(self, chat_id: int) -> dict[str, Any] | None:
        row = await self._require_pool().fetchrow(
            "SELECT state, payload FROM dialog_states WHERE chat_id = $1",
            chat_id,
        )
        if row is None:
            return None
        raw_payload = row["payload"]
        parsed: object = raw_payload
        if isinstance(raw_payload, str):
            try:
                parsed = json.loads(raw_payload)
            except ValueError:
                parsed = {}
        if not isinstance(parsed, dict):
            parsed = {}
        return {"state": row["state"], "payload": parsed}

    async def set_state(
        self,
        chat_id: int,
        state: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        await self._require_pool().execute(
            "INSERT INTO dialog_states (chat_id, state, payload, updated_at) "
            "VALUES ($1, $2, $3::jsonb, now()) "
            "ON CONFLICT (chat_id) DO UPDATE SET "
            "state = EXCLUDED.state, payload = EXCLUDED.payload, updated_at = now()",
            chat_id,
            state,
            json.dumps(payload or {}, ensure_ascii=False),
        )

    async def clear_state(self, chat_id: int) -> None:
        await self._require_pool().execute(
            "DELETE FROM dialog_states WHERE chat_id = $1",
            chat_id,
        )
