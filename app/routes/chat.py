# app/routes/chat.py
from fastapi import APIRouter, Request
from app.ai_crm_assistant import run_ai
# from app.llm.agent import agent
from app.schemas.chat import ChatRequest
from app.tools.analytics import ticket_stats

router = APIRouter()

@router.post("/chat")
async def chat(req: ChatRequest,request:Request):
    reply = await run_ai(req.message)
    return {"reply": reply}

@router.get("/stats")
async def get_stats():
    return await ticket_stats()