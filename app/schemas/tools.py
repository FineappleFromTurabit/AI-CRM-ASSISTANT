from pydantic import BaseModel

class CreateTicketTool(BaseModel):

    customer_id: int
    title: str
    description: str
    priority: str
    assigned_to: int | None = None