"""SkyHaven Airways flight-status assistant (Part 1)."""

import os

from google.adk import Agent

from .flight_data import flights_between, lookup_flight


def get_flight_status(flight_number: str) -> dict:
    """Get the live status of a SkyHaven Airways flight.

    Use this whenever a customer asks whether a flight is on time, delayed,
    cancelled, or which gate it departs from.

    Args:
        flight_number: The SkyHaven flight number, for example "SH204".

    Returns:
        A dict with "status": "success" and the flight details, or
        "status": "error" and an "error_message" the agent can relay.
    """
    flight = lookup_flight(flight_number)
    if flight is None:
        return {
            "status": "error",
            "error_message": f"No SkyHaven flight found with number {flight_number}.",
        }
    return {
        "status": "success",
        "flight_number": flight_number.upper(),
        **flight,
    }


def find_flights(origin: str, destination: str) -> dict:
    """List today's SkyHaven flights between two airports.

    Args:
        origin: Three-letter IATA airport code the customer departs from, e.g. "LHR".
        destination: Three-letter IATA airport code the customer flies to, e.g. "JFK".

    Returns:
        A dict with "status" and a list of "flights", each with its number,
        scheduled departure and current status.
    """
    matches = flights_between(origin, destination)
    if not matches:
        return {
            "status": "error",
            "error_message": f"SkyHaven has no flights from {origin} to {destination} today.",
        }
    return {
        "status": "success",
        "flights": [
            {
                "flight_number": number,
                "scheduled_departure": flight["scheduled_departure"],
                "flight_status": flight["flight_status"],
            }
            for number, flight in matches
        ],
    }


root_agent = Agent(
    name="skyhaven_assistant",
    model=os.getenv("ADK_MODEL", "gemini-3.5-flash"),
    description="Answers questions about SkyHaven Airways flight status and schedules.",
    instruction="""
You are the SkyHaven Airways customer assistant.

- Use get_flight_status for questions about a specific flight.
- Use find_flights when the customer gives a route instead of a flight number.
- Only state facts that a tool returned. Never guess times, gates or reasons.
- If a flight is DELAYED or CANCELLED, say so plainly, give the reason if the
  tool provided one, and say that rebooking help is available from an agent.
- If a tool returns an error, apologise briefly and ask the customer to check
  the flight number or route.
- Keep answers short and friendly: two or three sentences.
""",
    tools=[get_flight_status, find_flights],
)
