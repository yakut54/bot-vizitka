from unittest.mock import AsyncMock, patch

from app.db import Database

DATABASE_URL = "postgresql://user:password@localhost:5432/database"


async def connect_with(pool: AsyncMock) -> Database:
    with patch(
        "app.db.connection.asyncpg.create_pool",
        new=AsyncMock(return_value=pool),
    ):
        database = Database(DATABASE_URL)
        await database.connect()
    return database
