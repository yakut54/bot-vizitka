from typing import Any


class FakeClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.answers: list[dict[str, Any]] = []
        self.fail_answers = False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        self.messages.append({"chat_id": chat_id, "text": text, "keyboard": keyboard})

    async def answer_callback(
        self,
        callback_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        if self.fail_answers:
            raise RuntimeError("answers failed")
        self.answers.append({"callback_id": callback_id, "text": text, "keyboard": keyboard})
