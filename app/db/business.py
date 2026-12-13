from typing import Any

from app.db.base import PoolProvider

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


class BusinessMixin(PoolProvider):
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
            "INSERT INTO services (title, price, description) VALUES ($1, $2, $3) "
            "RETURNING id",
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
