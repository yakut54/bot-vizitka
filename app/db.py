import asyncpg
from asyncpg import Pool


class Database:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._pool: Pool | None = None

    async def connect(self) -> None:
        if self._pool is not None:
            return
        self._pool = await asyncpg.create_pool(
            dsn=self._database_url,
            min_size=1,
            max_size=5,
            command_timeout=5,
        )

    async def ping(self) -> None:
        if self._pool is None:
            raise RuntimeError("Database is not connected")
        await self._pool.fetchval("SELECT 1")

    async def close(self) -> None:
        if self._pool is None:
            return
        await self._pool.close()
        self._pool = None
