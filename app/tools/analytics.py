from app.tools.tickets import get_tickets


async def ticket_stats():
    tickets = await get_tickets()

    open_count = 0
    closed_count = 0
    high_priority = 0

    for t in tickets:
        print("-----")
        print(t)
        status = t.get("status", "")
        priority = t.get("priority", "")
        if priority != None: priority = priority.lower()
        if status == '1':
            open_count += 1
        elif status == '4':
            closed_count += 1

        if priority == "high":
            high_priority += 1

    return {
        "total": len(tickets),
        "open": open_count,
        "closed": closed_count,
        "high_priority": high_priority
    }
