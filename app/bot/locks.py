import asyncio

MAX_TRACKED = 1000


class ChatLocks:
    """Сериализует обработку событий одного чата, чтобы состояния не врастали."""

    def __init__(self) -> None:
        self._locks: dict[int, asyncio.Lock] = {}

    def get(self, chat_id: int) -> asyncio.Lock:
        if len(self._locks) > MAX_TRACKED:
            self._locks.clear()
        lock = self._locks.get(chat_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[chat_id] = lock
        return lock

    def __call__(self, chat_id: int) -> asyncio.Lock:
        return self.get(chat_id)
