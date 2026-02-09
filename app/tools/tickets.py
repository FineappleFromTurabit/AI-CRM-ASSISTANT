# app/tools/tickets.py
import httpx
from app.config import CRM_SYNC_BASE, INTERNAL_API_BASE

async def get_tickets(
    customer_name: str | None = None,
    status: str | None = None,
    priority: str | None = None,
):
    params = {}
    if customer_name:
        params["customer_name"] = customer_name
    if status:
        params["status"] = status
    if priority:
        params["priority"] = priority

    async with httpx.AsyncClient() as client:
        res = await client.get(f"{CRM_SYNC_BASE}/sync/tickets/hubspot", params=params)
        res.raise_for_status()
        return res.json().get("tickets", [])

# app/tools/tickets.py


async def create_ticket(
    customer_id: int,
    title: str,
    description: str,
    priority: str,
    assigned_to: int | None = None
):
    payload = {
        "customer_id": customer_id,
        "title": title,
        "description": description,
        "priority": priority.upper(),
        "assigned_to": assigned_to
    }

    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.post(
            f"{CRM_SYNC_BASE}/sync/tickets/create/direct",
            json=payload
        )
        res.raise_for_status()
        data =  res.json()
    print("-------------------")
    print("Ticket created:", data)
    print("-------------------")

    return {
        "hubspot_id": data.get("id") or data.get("hubspot_id"),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "open"
    }