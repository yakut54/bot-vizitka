from typing import Any


class FakeClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.answers: list[dict[str, Any]] = []
        self.edits: list[dict[str, Any]] = []
        self.fail_answers = False
        self.fail_edits = False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> str | None:
        self.messages.append({"chat_id": chat_id, "text": text, "keyboard": keyboard})
        return f"mid.sent.{len(self.messages)}"

    async def edit_message(
        self,
        message_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        if self.fail_edits:
            raise RuntimeError("edit failed")
        self.edits.append({"mid": message_id, "text": text, "keyboard": keyboard})

    async def detach_keyboard(self, message_id: str) -> None:
        if self.fail_edits:
            raise RuntimeError("edit failed")
        self.edits.append({"mid": message_id, "text": None, "keyboard": None})

    async def answer_callback(
        self,
        callback_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        if self.fail_answers:
            raise RuntimeError("answers failed")
        self.answers.append({"callback_id": callback_id, "text": text, "keyboard": keyboard})
