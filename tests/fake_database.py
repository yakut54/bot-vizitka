from typing import Any


class FakeDatabase:
    def __init__(
        self,
        business: dict[str, Any] | None = None,
        services: list[dict[str, Any]] | None = None,
        leads: list[dict[str, Any]] | None = None,
        states: dict[int, dict[str, Any]] | None = None,
    ) -> None:
        self.business = business or {
            "name": "Тестовый бизнес",
            "description": "Описание бизнеса",
            "address": "ул. Ленина, 1",
            "phone": "+7 900 000-00-00",
            "website": "https://example.com",
            "working_hours": "10:00-20:00",
        }
        self.services = list(services or [])
        self.leads = list(leads or [])
        self.states = dict(states or {})
        self.business_updates: list[tuple[str, str]] = []
        self.created_leads: list[dict[str, Any]] = []
        self.closed_leads: list[int] = []

    async def get_business(self) -> dict[str, Any]:
        return dict(self.business)

    async def update_business(self, field: str, value: str) -> None:
        self.business_updates.append((field, value))
        self.business[field] = value

    async def list_services(self) -> list[dict[str, Any]]:
        return [dict(service) for service in self.services]

    async def add_service(self, title: str, price: str, description: str) -> int:
        service_id = len(self.services) + 1
        self.services.append(
            {
                "id": service_id,
                "title": title,
                "price": price,
                "description": description,
            }
        )
        return service_id

    async def delete_service(self, service_id: int) -> bool:
        before = len(self.services)
        self.services = [service for service in self.services if service["id"] != service_id]
        return len(self.services) != before

    async def create_lead(
        self,
        chat_id: int,
        user_id: int | None,
        name: str,
        contact: str,
        question: str,
    ) -> int:
        lead_id = len(self.created_leads) + 1
        self.created_leads.append(
            {
                "id": lead_id,
                "chat_id": chat_id,
                "user_id": user_id,
                "name": name,
                "contact": contact,
                "question": question,
                "status": "new",
            }
        )
        return lead_id

    async def list_leads(self, limit: int = 5) -> list[dict[str, Any]]:
        return [dict(lead) for lead in self.leads[:limit]]

    async def close_lead(self, lead_id: int) -> bool:
        for lead in self.leads:
            if lead["id"] == lead_id and lead["status"] != "done":
                lead["status"] = "done"
                self.closed_leads.append(lead_id)
                return True
        return False

    async def get_state(self, chat_id: int) -> dict[str, Any] | None:
        state = self.states.get(chat_id)
        if state is None:
            return None
        return {"state": state["state"], "payload": dict(state["payload"])}

    async def set_state(
        self,
        chat_id: int,
        state: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.states[chat_id] = {"state": state, "payload": dict(payload or {})}

    async def clear_state(self, chat_id: int) -> None:
        self.states.pop(chat_id, None)
