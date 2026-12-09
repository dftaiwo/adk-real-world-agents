"""A small second agent that turns a returns conversation into a typed ticket."""

import os
from typing import Literal

from google.adk import Agent
from pydantic import BaseModel, Field


class ReturnTicket(BaseModel):
    """What the warehouse system needs to process a return."""

    return_id: str = Field(
        description="Return id from the conversation, e.g. RA-1A2B3C4D."
    )
    order_id: str = Field(description="CartNest order number, e.g. CN-1001.")
    sku: str = Field(description="SKU of the returned item, e.g. KET-200.")
    reason_category: Literal[
        "damaged", "faulty", "wrong_item", "changed_mind", "other"
    ]
    summary: str = Field(
        description="One neutral sentence for the warehouse team."
    )
    needs_human_follow_up: bool = Field(
        description="True if the customer is upset, mentions safety, or asked for something the assistant could not do."
    )


ticket_agent = Agent(
    name="return_ticket_writer",
    model=os.getenv("ADK_MODEL", "gemini-3.5-flash"),
    description="Writes a structured return ticket from a support transcript.",
    instruction=(
        "You receive the transcript of a CartNest returns conversation. "
        "Fill in the return ticket using only facts stated in the transcript."
    ),
    output_schema=ReturnTicket,
    output_key="return_ticket",
)
