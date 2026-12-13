from dataclasses import dataclass

from app.db import Database
from app.max_client import MaxClient


@dataclass(frozen=True)
class BotContext:
    db: Database
    client: MaxClient
    owner_chat_id: int = 0

    def is_owner(self, chat_id: int) -> bool:
        return self.owner_chat_id > 0 and chat_id == self.owner_chat_id
