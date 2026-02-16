import json
import re
from google import genai
from app.llm.prompts import SYSTEM_PROMPT
from app.config import GEMINI_API_KEY, MODEL_NAME

client = genai.Client(
    api_key=GEMINI_API_KEY
)

def extract_json(text: str) -> dict:
    """
    Safely extract JSON from LLM output
    """
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError("No JSON found")
    return json.loads(match.group())




async def analyze_intent(message: str) -> dict:
    prompt = f"""
{SYSTEM_PROMPT}

User message:
"{message}"
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    try:
        return extract_json(response.text)
    except Exception:
        return {
            "action": "GENERAL_CHAT",
            "reply": "Sorry, I couldn’t understand that.",
            "data": {}
        }
