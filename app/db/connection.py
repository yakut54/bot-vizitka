import logging

import asyncpg

from app.db.base import PoolProvider
from app.db.maintenance import MaintenanceMixin
from app.db.schema import SCHEMA_STATEMENTS

logger = logging.getLogger(__name__)


class ConnectionMixin(MaintenanceMixin, PoolProvider):
    def __init__(self, database_url: str, retention_days: int = 30) -> None:
        self._database_url = database_url
        self._retention_days = retention_days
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
        try:
            await self.purge_expired(self._retention_days)
        except Exception:
            logger.exception("Failed to purge expired data")

    async def ping(self) -> None:
        await self._require_pool().fetchval("SELECT 1")

    async def close(self) -> None:
        if self._pool is None:
            return
        await self._pool.close()
        self._pool = None
