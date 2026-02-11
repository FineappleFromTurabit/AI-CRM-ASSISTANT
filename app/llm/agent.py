# # app/llm/agent.py
# from langchain.agents import initialize_agent, Tool
# from langchain.chat_models import ChatOpenAI
# from app.tools.tickets import get_tickets, create_ticket
# from app.tools.analytics import ticket_stats

# tools = [
#     Tool.from_function(get_tickets),
#     Tool.from_function(create_ticket),
#     Tool.from_function(ticket_stats),
# ]

# llm = ChatOpenAI(temperature=0)

# agent = initialize_agent(
#     tools=tools,
#     llm=llm,
#     agent="openai-functions",
#     verbose=True
# )
# app/agent.py
import json
import os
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
    print('------------------------------1---------------------')
    print('------------------------------2---------------------')
    print('------------------------------3---------------------')
    print("LLM response:", response.text)
    print('-------------------------------1--------------------')
    print('-------------------------------2--------------------')
    print('-------------------------------3--------------------')

    try:
        return extract_json(response.text)
    except Exception:
        return {
            "action": "GENERAL_CHAT",
            "reply": "Sorry, I couldn’t understand that.",
            "data": {}
        }
