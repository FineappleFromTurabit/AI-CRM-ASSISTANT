# app/ai_crm_assistant.py

from app.llm.agent import analyze_intent
from app.tools.tickets import assign_ticket_logic, delete_ticket, get_tickets, create_ticket,create_customer, get_tickets_by_owner,update_ticket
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

    # Detect open tickets
    elif "open" in message:
        filters["status"] = "OPEN"

    # Detect customer_id
    match = re.search(r"customer\s*(\d+)", message)
    if match:
        filters["customer_id"] = int(match.group(1))

    return filters



async def run_ai(message: str):
    """
    Central AI controller.
    Decides what to do based on intent and routes
    to deterministic logic or AI reasoning.
    """
    # --------------------------------------------------
    # LLM INTENT ANALYSIS
    # --------------------------------------------------
    intent = await analyze_intent(message)

    action = intent.get("action")
    data = intent.get("data", {})



    if action == "VIEW_TICKETS":
        filters = extract_filters(message)
        tickets = await get_tickets(**filters)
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
            
            if data.get('ticket_id'):
                if t.get('hubspot_id') != data['ticket_id']:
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
        tickets = await get_tickets()
        prompt = f"""
You are a CRM analytics assistant.

You are given a list of support tickets.
Analyze them and provide:
- total ticket count
- number of open vs closed tickets
- high priority issues
- main problem patterns
- clear recommendation on what to work on first

Rules:
- Base your analysis ONLY on provided data
- Be concise and professional
- No JSON required, respone in whatever user said format they want (text, table, bullet points, etc)
-also provide ticket data if user wants to see it, but only if they explicitly ask for it, otherwise just provide the analysis and recommendation

input : {stats} {message} 

you have to filter tickets as user said from this data {tickets}
EXAMPLE USER REQUESTS:today ticket so you have to filter column created_at with today date, or give me high priority ticket so you have to filter column priority with high value, or give me open ticket so you have to filter column status with open value, or give me high priority open ticket so you have to filter column priority with high value and column status with open value, etc
"""
        response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
        return response.text.strip()

    # --------------------------------------------------
    # CREATE TICKET → TOOL EXECUTION
    # --------------------------------------------------
    if action == "CREATE_TICKET":
        customer_id = data.get("customer_mail")
        raw_text = f"{data.get('title', '')}\n{data.get('description', '')}".strip()

        if not raw_text:
            return "Please describe the issue so I can create the ticket."

        # Let AI improve title & description
        title, description = await ai_generate_title_description(raw_text)

        priority = data.get("priority", "medium")
        assigned_to = data.get("assigned_to")

        if not customer_id:
            
            return "Please provide a mail of customer to create the ticket."


        if not title:
            return "Please provide a title for the ticket."

        ticket = await create_ticket(
            customer_id=customer_id,
            title=title,
            description=description,
            priority=priority,
            assigned_to=assigned_to
        )

        return f"Ticket created successfully (Title: {ticket['title']})"
    
    if action == "ADD_CUSTOMER":
    # Use .get() with defaults to avoid errors
        mail = data.get("customer_mail", "")
        
        # Check for 'firstname' OR 'customer_name' (AI can be inconsistent)
        name = data.get("firstname")
        
        company = data.get("company", "")

        # Ensure we don't send empty required fields
        if not mail or not name:
            return "Error: I need both an email and a name to create a customer."

        # Call the API
        customer = await create_customer(mail=mail, name=name, company=company)
        
        return f"Customer '{name}' from '{company}' added successfully!"
    
    if action == "DELETE_TICKET": 
        ticket_id = data.get("ticket_id")
        if not ticket_id:
            return "Please provide the ticket ID to delete."
        # Here you would call your delete_ticket function
        del_ticket = await delete_ticket(ticket_id)
        if del_ticket["status"] == 200:
            return f"Ticket with ID {ticket_id} deleted successfully!"
        elif del_ticket["status"] == 404:
            return f"Failed to delete ticket with ID {ticket_id}. Please verify the ticket exists."
        elif del_ticket["status"] == 401:
            return f"Unauthorized. Please check your API token."
        elif del_ticket["status"] == 400:
            return f"Bad request. Please check the ticket ID format."
        elif del_ticket["status"] == 403:
            return f"Forbidden. You don't have permission to delete this ticket."
        else:
            return f"Failed to delete ticket with ID {ticket_id}. Status code: {del_ticket['status']}. Message: {del_ticket['message']}"
            
    if action == "ASSIGN_TICKET":

        ticket_id = data.get("ticket_id")
        assigned_to = data.get("assigned_to")

        if not ticket_id:
            return "Which ticket should I assign?"

        if not assigned_to:
            return "Which agent should I assign it to?"

        await assign_ticket_logic(ticket_id, assigned_to)

        return f"✅ Ticket {ticket_id} assigned successfully"

    
    if action == "UPDATE_TICKET":
        hubspot_ticket_id = data.get("ticket_id")
        if not hubspot_ticket_id:
            return "Please provide the ticket ID to update."
        title = None
        if data.get("title"):
            title = data["title"]
        description = None
        if data.get("description"):
            description = data["description"]
        priority = None
        if data.get("priority"):
            priority = data["priority"]
        status_stage = None
        if data.get("status"):
            status_stage = data["status"]

        updated_ticket = await update_ticket(hubspot_ticket_id, title, description, priority, status_stage)
        return f"Ticket with ID {hubspot_ticket_id} updated successfully!"
    


    if action == "VIEW_ASSIGNED_TICKETS":

        assigned_to = data.get("assigned_to")

        if not assigned_to:
            return "Which agent should I check workload for?"

        tickets = await get_tickets_by_owner(assigned_to)

        return {
            "type": "workload",
            "data": {
                "tickets": tickets
            }
        }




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


