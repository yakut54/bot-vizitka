from app.db.base import PoolProvider


def _count(result: object) -> int:
    if isinstance(result, str) and result.rsplit(" ", 1)[-1].isdigit():
        return int(result.rsplit(" ", 1)[-1])
    return 0


class MaintenanceMixin(PoolProvider):
    """Чистит устаревшие данные: события и состояния диалогов."""

    async def purge_expired(self, retention_days: int) -> int:
        pool = self._require_pool()
        updates = _count(
            await pool.execute(
                "DELETE FROM max_updates WHERE received_at < now() - make_interval(days => $1)",
                retention_days,
            )
        )
        states = _count(
            await pool.execute(
                "DELETE FROM dialog_states WHERE updated_at < now() - make_interval(days => $1)",
                retention_days,
            )
        )
        return updates + states
