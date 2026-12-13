from typing import Any

import httpx


class MaxClient:
    def __init__(self, base_url: str, token: str, timeout: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout

    async def send_message(
        self,
        chat_id: int,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> str | None:
        payload: dict[str, Any] = {"text": text}
        if keyboard is not None:
            payload["attachments"] = [keyboard]
        data = await self._request(
            "POST",
            "/messages",
            params={"chat_id": chat_id},
            payload=payload,
        )
        message = data.get("message")
        body = message.get("body") if isinstance(message, dict) else None
        mid = body.get("mid") if isinstance(body, dict) else None
        return mid if isinstance(mid, str) else None

    async def edit_message(
        self,
        message_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {"text": text}
        if keyboard is not None:
            payload["attachments"] = [keyboard]
        else:
            payload["attachments"] = []
        await self._request(
            "PUT",
            "/messages",
            params={"message_id": message_id},
            payload=payload,
        )

    async def answer_callback(
        self,
        callback_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        message: dict[str, Any] = {"text": text}
        if keyboard is not None:
            message["attachments"] = [keyboard]
        await self._request(
            "POST",
            "/answers",
            params={"callback_id": callback_id},
            payload={"message": message},
        )

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any],
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(
            timeout=self._timeout,
            follow_redirects=False,
        ) as client:
            response = await client.request(
                method,
                f"{self._base_url}{path}",
                params=params,
                json=payload,
                headers={"Authorization": self._token},
            )
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, dict) else {}
