# app/main.py
from fastapi import FastAPI
from app.routes.chat import router as chat_router

app = FastAPI(
    title="AI CRM Assistant",
    version="1.0.0"
)

app.include_router(chat_router)

@app.get("/health")
def health():
    return {"status": "ok"}