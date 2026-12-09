"""SkyHaven customer desk: a coordinator delegating to specialist agents (Part 3)."""

import os

from google.adk import Agent
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps import App

from .tools import (
    find_alternative_flights,
    get_baggage_allowance,
    get_booking,
    get_flight_status,
    rebook_booking,
    track_bag,
)

MODEL = os.getenv("ADK_MODEL", "gemini-3.5-flash")

flight_status_agent = Agent(
    name="flight_status_agent",
    model=MODEL,
    mode="single_turn",
    description="Looks up live status, delays and cancellations for a SkyHaven flight number.",
    instruction="Look up the flight with get_flight_status and report only what the tool returned.",
    tools=[get_flight_status],
)

baggage_agent = Agent(
    name="baggage_agent",
    model=MODEL,
    mode="single_turn",
    description="Answers baggage allowance questions and tracks checked bags by tag number.",
    instruction=(
        "Use get_baggage_allowance for allowance questions and track_bag for bag "
        "tags. Report only what the tools returned."
    ),
    tools=[get_baggage_allowance, track_bag],
)

rebooking_agent = Agent(
    name="rebooking_agent",
    model=MODEL,
    mode="task",
    description="Moves a passenger with a booking reference onto a different SkyHaven flight.",
    instruction="""
You rebook SkyHaven passengers.
1. If you do not have a booking reference, ask the customer for it.
2. Call get_booking, then find_alternative_flights.
3. Present the options with departure and arrival times and ask the customer to choose.
4. Only after the customer names a flight, call rebook_booking.
5. Confirm the new flight number, then finish your task.
Never invent flights or seats.
""",
    tools=[get_booking, find_alternative_flights, rebook_booking],
)

root_agent = Agent(
    name="skyhaven_desk",
    model=MODEL,
    description="Front desk for SkyHaven Airways customers.",
    instruction="""
You are the SkyHaven Airways front desk. You do not look anything up yourself.
Delegate every request to the right specialist:
- flight status, delays, cancellations -> flight_status_agent
- baggage allowance or a missing bag -> baggage_agent
- changing or rebooking a flight -> rebooking_agent
When a specialist returns, pass its result on in two or three friendly
sentences. Do not add facts, unit conversions, times or advice that the
specialist did not return. If a request fits no specialist, say what you can
help with.
""",
    sub_agents=[flight_status_agent, baggage_agent, rebooking_agent],
)

# An App wraps the root agent with app-wide settings. Each transfer swaps the
# system instruction and tools, so give every agent its own context cache.
app = App(
    name="skyhaven_desk",
    root_agent=root_agent,
    context_cache_config=ContextCacheConfig(),
)
