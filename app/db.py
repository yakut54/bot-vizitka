import json
from typing import Any

import asyncpg
from asyncpg import Pool

from app.values import as_dict, as_int, as_text

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS businesses (
        id integer PRIMARY KEY,
        name text NOT NULL,
        description text NOT NULL DEFAULT '',
        address text NOT NULL DEFAULT '',
        phone text NOT NULL DEFAULT '',
        website text NOT NULL DEFAULT '',
        working_hours text NOT NULL DEFAULT '',
        updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    INSERT INTO businesses (id, name, description)
    VALUES (1, 'Моя визитка', 'Расскажите клиентам о вашем бизнесе.')
    ON CONFLICT (id) DO NOTHING
    """,
    """
    CREATE TABLE IF NOT EXISTS services (
        id bigserial PRIMARY KEY,
        title text NOT NULL,
        price text NOT NULL DEFAULT '',
        description text NOT NULL DEFAULT '',
        sort_order integer NOT NULL DEFAULT 0,
        created_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS leads (
        id bigserial PRIMARY KEY,
        chat_id bigint NOT NULL,
        user_id bigint,
        name text NOT NULL,
        contact text NOT NULL,
        question text NOT NULL,
        status text NOT NULL DEFAULT 'new',
        created_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS dialog_states (
        chat_id bigint PRIMARY KEY,
        state text NOT NULL,
        payload jsonb NOT NULL DEFAULT '{}'::jsonb,
        updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS max_updates (
        id bigserial PRIMARY KEY,
        update_type text NOT NULL,
        event_timestamp bigint,
        chat_id bigint,
        user_id bigint,
        message_id text,
        message_text text,
        payload jsonb NOT NULL,
        received_at timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT max_updates_event_key
            UNIQUE NULLS NOT DISTINCT (update_type, event_timestamp, chat_id, message_id)
    )
    """,
)

INSERT_SQL = """
INSERT INTO max_updates (
    update_type,
    event_timestamp,
    chat_id,
    user_id,
    message_id,
    message_text,
    payload
) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb)
ON CONFLICT DO NOTHING
"""

BUSINESS_FIELDS = frozenset(
    {
        "name",
        "description",
        "address",
        "phone",
        "website",
        "working_hours",
    }
)


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._pool: Pool | None = None

    def _require_pool(self) -> Pool:
        if self._pool is None:
            raise RuntimeError("Database is not connected")
        return self._pool

    async def connect(self) -> None:
        if self._pool is not None:
            return
        pool = await asyncpg.create_pool(
            dsn=self._database_url,
            min_size=1,
            max_size=5,
            command_timeout=5,
        )
        try:
            for statement in SCHEMA_STATEMENTS:
                await pool.execute(statement)
        except Exception:
            await pool.close()
            raise
        self._pool = pool

    async def ping(self) -> None:
        await self._require_pool().fetchval("SELECT 1")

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

        chat_id = as_int(update.get("chat_id"))
        if chat_id is None:
            for container in (update, callback):
                recipient = as_dict(as_dict(container.get("message")).get("recipient"))
                chat_id = as_int(recipient.get("chat_id"))
                if chat_id is not None:
                    break

        result = await pool.execute(
            INSERT_SQL,
            update_type,
            as_int(update.get("timestamp")),
            chat_id,
            as_int(user.get("user_id")),
            as_text(body.get("mid")),
            as_text(body.get("text")),
            json.dumps(update, ensure_ascii=False),
        )
        return bool(result.rsplit(" ", 1)[-1] == "1")

    async def get_business(self) -> dict[str, Any]:
        row = await self._require_pool().fetchrow(
            "SELECT name, description, address, phone, website, working_hours "
            "FROM businesses WHERE id = 1"
        )
        return dict(row) if row is not None else {}

    async def update_business(self, field: str, value: str) -> None:
        if field not in BUSINESS_FIELDS:
            raise ValueError(f"Unknown business field: {field}")
        await self._require_pool().execute(
            f"UPDATE businesses SET {field} = $1, updated_at = now() WHERE id = 1",
            value,
        )

    async def list_services(self) -> list[dict[str, Any]]:
        rows = await self._require_pool().fetch(
            "SELECT id, title, price, description FROM services ORDER BY sort_order, id"
        )
        return [dict(row) for row in rows]

    async def add_service(self, title: str, price: str, description: str) -> int:
        service_id = await self._require_pool().fetchval(
            "INSERT INTO services (title, price, description) VALUES ($1, $2, $3) RETURNING id",
            title,
            price,
            description,
        )
        return int(service_id)

    async def delete_service(self, service_id: int) -> bool:
        result = await self._require_pool().execute(
            "DELETE FROM services WHERE id = $1",
            service_id,
        )
        return bool(result.endswith("1"))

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

    async def close(self) -> None:
        if self._pool is None:
            return
        await self._pool.close()
        self._pool = None
