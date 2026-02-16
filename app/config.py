from dotenv import load_dotenv
import os
load_dotenv()

GEMINI_API_KEY = 'AIzaSyAK5e0_Mp1YLc4kY3PI0HFg6H7AY1VvmDw'

OPENAI_API_KEY=os.getenv("OPENAI_API_KEY")
REDIS_URL='redis://localhost:6379'
INTERNAL_API_BASE='http://127.0.0.1:8000'
CRM_SYNC_BASE='http://192.168.1.107:8001'
MODEL_NAME = 'gemini-2.5-flash-lite'