# app/tools/tickets.py
# from  import headers
from wsgiref import headers
import requests
import httpx
from fastapi import Request,HTTPException
from app.config import CRM_SYNC_BASE, INTERNAL_API_BASE
from app.redis_client import get_cached, set_cached, delete_cached
# from ui.streamlit_app import headers
async def get_tickets(
    customer_id: int | None = None,
    status: str | None = None,
    priority: str | None = None,
    request: Request = None
):
    params = {}
    if customer_id is not None:
        params["customer_id"] = customer_id
    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }

    if status:
        params["status"] = status
    if priority:
        params["priority"] = priority

    async with httpx.AsyncClient() as client:
        res = await client.get(f"{CRM_SYNC_BASE}/sync/tickets/hubspot", params=params,headers = headers)
        res.raise_for_status()
        return res.json().get("tickets", [])

# app/tools/tickets.py


async def create_ticket(
    customer_id: str,
    title: str,
    description: str,
    priority: str,
    assigned_to: int | None = None
):
    payload = {
        "customer_mail": customer_id,
        "title": title,
        "description": description,
        "priority": priority.upper(),
        "assigned_to": assigned_to
    }
    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.post(
            f"{CRM_SYNC_BASE}/sync/tickets/create/direct",
            json=payload,headers=headers
        )
        res.raise_for_status()
        data =  res.json()


    return {
        "hubspot_id": data.get("id") or data.get("hubspot_id"),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "open"
    }

async def create_customer(mail: str, name: str, company: str):
    payload = {
        "email": mail,
        "name": name,
        "company": company
    }
    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.post(
            f"{CRM_SYNC_BASE}/sync/customers/create/direct",
            json=payload,headers=headers
        )
        res.raise_for_status()
        data =  res.json()

    return {
        "id": data.get("id"),
        "mail": mail,
        "name": name,   
        "company": company
    }

async def delete_ticket(ticket_id: str):
    token = get_cached("token") 
    headers = {"Authorization": f"Bearer {token}" } 
    response = requests.delete(f"{CRM_SYNC_BASE}/sync/tickets/{ticket_id}", headers=headers)
    return {
        "status": response.status_code,
        "message": response.text
    }

async def update_ticket(hubspot_ticket_id: str, title: str | None = None, description: str | None = None, priority: str | None = None, status_stage: str | None = None):
    payload = {}
    if title:
        payload["title"] = title
    if description:
        payload["description"] = description
    if priority:
        payload["priority"] = priority.upper()
    if status_stage:
        payload["status_stage"] = status_stage.lower()

    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.patch(
            f"{CRM_SYNC_BASE}/sync/tickets/{hubspot_ticket_id}",
            json=payload,headers=headers
        )
        res.raise_for_status()
        data =  res.json()
    return data

async def assign_ticket_logic(ticket_id: str, assigned_to: str):
    payload = {
        "assigned_to": assigned_to
    }
    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.patch(
            f"{CRM_SYNC_BASE}/sync/tickets/{ticket_id}/assign",
            json=payload,headers=headers
        )
        res.raise_for_status()
        data =  res.json()
    return data

async def get_tickets_by_owner(owner_id: int):
    token = get_cached("token")
    headers = {
        "Authorization": f"Bearer {token}"
    }
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{CRM_SYNC_BASE}/sync/agents/{owner_id}/workload", headers=headers)
        res.raise_for_status()
        return res.json().get("tickets", [])
