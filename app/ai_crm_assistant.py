# app/ai_crm_assistant.py

from app.llm.agent import analyze_intent
from app.tools.tickets import get_tickets, create_ticket
from app.tools.analytics import ticket_stats
from app.llm.agent import client
from app.config import MODEL_NAME
import json
from app.llm.agent import extract_json
import re



def extract_filters(message: str):
    message = message.lower()

    filters = {
        "status": None,
        "customer_id": None
    }

    # Detect closed tickets
    if "inprogress" in message:
        filters["status"] = "INPROGRESS"

    if "closed" in message:
        filters["status"] = "CLOSED"

    # Detect open tickets (optional)
    elif "open" in message:
        filters["status"] = "OPEN"

    # Detect customer_id
    match = re.search(r"customer\s*(\d+)", message)
    if match:
        filters["customer_id"] = int(match.group(1))

    return filters


# --------------------------------------------------
# MAIN AI ORCHESTRATOR
# --------------------------------------------------
async def run_ai(message: str):
    """
    Central AI controller.
    Decides what to do based on intent and routes
    to deterministic logic or AI reasoning.
    """
    

    # --------------------------------------------------
    # HARD ROUTE: VIEW TICKETS (NO AI THINKING)
    # --------------------------------------------------
    # if "view tickets" in message_lower or "table format" in message_lower:
    #     tickets = await get_tickets()
    #     return {
    #         "type": "tickets",
    #         "data": tickets
    #     }

    # --------------------------------------------------
    # LLM INTENT ANALYSIS
    # --------------------------------------------------
    intent = await analyze_intent(message)

    action = intent.get("action")
    data = intent.get("data", {})



    if action == "VIEW_TICKETS":
        filters = extract_filters(message)
        tickets = await get_tickets(**filters)
        print('- - - - - -  -- - - -- - - - -- - - - - -')
        print(tickets)
        filtered_tickets = []

        for t in tickets:

            keep = True

            # ---------------- STATUS FILTER ----------------
            if data.get("customer_mail") and t.get("customer_mail") != data["customer_mail"]:
                keep = False

            if data.get("status"):

                status_map = {
                    "open": "1",
                    "inprogress": "2",
                    "closed": "4"
                }

                expected_status = status_map.get(data["status"].lower())

                if expected_status and t["status"] != expected_status:
                    keep = False

            # ---------------- PRIORITY FILTER ----------------
            if data.get("priority"):

                if t.get("priority") != data["priority"].upper():
                    keep = False

            if keep:
                filtered_tickets.append(t)
            
        return {
            "type": "tickets",
            "data": filtered_tickets
        }
    # --------------------------------------------------
    # INSIGHTS → ANALYSIS / RECOMMENDATIONS
    # --------------------------------------------------
    if action == "INSIGHTS":
        stats = await ticket_stats()

        return (
            f"You have {stats['total']} total tickets.\n"
            f"{stats['open']} are open and {stats['closed']} are closed.\n"
            f"{stats['high_priority']} are high priority.\n\n"
            "Focus first on high-priority open tickets."
        )

    # --------------------------------------------------
    # CREATE TICKET → TOOL EXECUTION
    # --------------------------------------------------
    if action == "CREATE_TICKET":
        customer_id = data.get("customer_id")
        raw_text = f"{data.get('title', '')}\n{data.get('description', '')}".strip()

        if not raw_text:
            return "Please describe the issue so I can create the ticket."

        # Let AI improve title & description
        title, description = await ai_generate_title_description(raw_text)

        priority = data.get("priority", "medium")
        assigned_to = data.get("assigned_to")

        if not customer_id:
            return "Please provide a customer_id to create the ticket."

        if not title:
            return "Please provide a title for the ticket."

        ticket = await create_ticket(
            customer_id=customer_id,
            title=title,
            description=description,
            priority=priority,
            assigned_to=assigned_to
        )

        return f"✅ Ticket created successfully (Title: {ticket['title']})"

    # --------------------------------------------------
    # GENERAL CHAT / FALLBACK
    # --------------------------------------------------
    return intent.get("reply", "How can I help you?")


async def ai_generate_title_description(raw_text: str) -> tuple[str, str]:
    prompt = f"""
You are a senior CRM support analyst.

Your job is to convert raw, unstructured customer complaints into
PROFESSIONAL support ticket content.

RULES (VERY IMPORTANT):
- Do NOT repeat the input text verbatim
- Do NOT write short or generic sentences
- Expand the issue clearly and professionally
- Assume this will be read by a support engineer
- Write in formal business English

OUTPUT REQUIREMENTS:
- Title: 5–8 words, professional, descriptive
- Description: 2–4 complete sentences, detailed and clear
- Do NOT invent facts
- Do NOT mention the user or yourself
- Do NOT add solutions

INPUT TEXT:
{raw_text}

OUTPUT FORMAT (STRICT JSON ONLY):
{{
  "title": "...",
  "description": "..."
}}
"""


    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    try:
        data = extract_json(response.text)
        return data["title"], data["description"]
    except Exception:
        # 🔒 Safe fallback (never crash production)
        return (
            raw_text[:60] or "Customer Issue",
            raw_text
        )

