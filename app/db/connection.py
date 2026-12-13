import asyncpg

from app.db.base import PoolProvider
from app.db.schema import SCHEMA_STATEMENTS


class ConnectionMixin(PoolProvider):
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._pool = None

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

    async def close(self) -> None:
        if self._pool is None:
            return
        await self._pool.close()
        self._pool = None
