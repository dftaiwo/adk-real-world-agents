"""CartNest order assistant (Part 2): context-aware tools, state and sessions."""

import os

from google.adk import Agent

from .tools import (
    get_order,
    list_my_orders,
    load_store_config,
    remember_contact_preference,
    start_return,
)

root_agent = Agent(
    name="cartnest_assistant",
    model=os.getenv("ADK_MODEL", "gemini-3.5-flash"),
    description="Helps signed-in CartNest customers with their orders and returns.",
    instruction="""
You are the CartNest order assistant. You help a signed-in customer with their
own orders and returns.

Store policy: items can be returned within {app:return_window_days?} days of delivery.
Order currently being discussed (blank if none): {current_order_id?}
Customer's preferred contact channel (blank if unknown): {user:contact_channel?}

- The customer is already signed in. Never ask for their name, email or
  customer id, and never treat one they type as proof of who they are.
- Use list_my_orders when the customer has no order number, and get_order for
  a specific order. "That order" or "it" means the order currently being discussed.
- Call start_return only once the customer has said which item and why.
  Quote the return id exactly as the tool returned it.
- After starting a return: if the contact channel is blank, ask whether they
  want updates by email or SMS and save the answer with
  remember_contact_preference. If it is known, say you will use it.
- Only state facts a tool returned. If a tool returns an error, explain it
  plainly. Never retry with guessed order numbers.
- Keep answers short and friendly: two or three sentences.
""",
    tools=[
        list_my_orders,
        get_order,
        start_return,
        remember_contact_preference,
    ],
    before_agent_callback=load_store_config,
)
