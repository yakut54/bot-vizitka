from asyncpg import Pool


class PoolProvider:
    """Держит пул и даёт наследникам единый способ его получить."""

    _pool: Pool | None

    def _require_pool(self) -> Pool:
        if self._pool is None:
            raise RuntimeError("Database is not connected")
        return self._pool
